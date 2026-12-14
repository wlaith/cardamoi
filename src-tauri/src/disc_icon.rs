//! The app icon: a MiniDisc printed with the cover of what was watched last.
//! The disc style is a setting; the finished PNG is cached so a relaunch applies it without rendering.

use std::{
    collections::hash_map::DefaultHasher,
    hash::{Hash, Hasher},
    path::PathBuf,
    sync::Arc,
    time::Duration,
};

use base64::Engine;
use tauri::{AppHandle, Manager};

use crate::{AppState, db};

const COVER_TOKEN: &str = "__CARDAMOI_COVER__";
const SETTING: &str = "disc_style";
pub const DEFAULT_STYLE: &str = "ink";

#[cfg(target_os = "macos")]
const SIZE: u32 = 1024;
#[cfg(not(target_os = "macos"))]
const SIZE: u32 = 256;

struct Style {
    id: &'static str,
    plain: &'static str,
    template: &'static str,
}

macro_rules! style {
    ($id:literal) => {
        Style {
            id: $id,
            plain: include_str!(concat!("../../brand/assets/app-icon/disc/cardamoi-md-", $id, ".svg")),
            template: include_str!(concat!("../../brand/assets/app-icon/disc/cardamoi-md-", $id, ".cover-template.svg")),
        }
    };
}

static STYLES: [Style; 4] = [style!("ink"), style!("red"), style!("paper"), style!("ultramarine")];

/// Only one render at a time, so the last request is the last one applied.
static BUSY: tokio::sync::Mutex<()> = tokio::sync::Mutex::const_new(());

pub fn is_style(id: &str) -> bool {
    STYLES.iter().any(|s| s.id == id)
}

pub fn style_setting(conn: &rusqlite::Connection) -> String {
    db::get_setting(conn, SETTING)
        .ok()
        .flatten()
        .filter(|id| is_style(id))
        .unwrap_or_else(|| DEFAULT_STYLE.to_string())
}

pub fn save_style(conn: &rusqlite::Connection, id: &str) -> rusqlite::Result<()> {
    db::set_setting(conn, SETTING, id)
}

fn style_for(id: &str) -> &'static Style {
    STYLES.iter().find(|s| s.id == id).unwrap_or(&STYLES[0])
}

/// The icon as an SVG: the plain silver disc, or the template with `cover` printed on it.
fn build_svg(style: &Style, cover: Option<&[u8]>) -> String {
    let Some(bytes) = cover else { return style.plain.to_owned() };
    let mime = if bytes.starts_with(&[0xFF, 0xD8]) { "image/jpeg" } else { "image/png" };
    let b64 = base64::engine::general_purpose::STANDARD.encode(bytes);
    style.template.replace(COVER_TOKEN, &format!("data:{mime};base64,{b64}"))
}

fn render(svg: &str, size: u32) -> anyhow::Result<resvg::tiny_skia::Pixmap> {
    let mut options = resvg::usvg::Options::default();
    // Every glyph in the icons is outlined, so no fonts are needed.
    options.fontdb = Arc::new(resvg::usvg::fontdb::Database::new());
    let tree = resvg::usvg::Tree::from_str(svg, &options)?;
    let mut pixmap = resvg::tiny_skia::Pixmap::new(size, size).ok_or_else(|| anyhow::anyhow!("empty icon size"))?;
    let scale = size as f32 / tree.size().width();
    resvg::render(&tree, resvg::tiny_skia::Transform::from_scale(scale, scale), &mut pixmap.as_mut());
    Ok(pixmap)
}

fn cache_file(dir: &std::path::Path, style: &Style, poster: Option<&str>) -> PathBuf {
    let mut hasher = DefaultHasher::new();
    (style.id, poster, style.plain, style.template, SIZE).hash(&mut hasher);
    dir.join(format!("disc-icon-{:016x}.png", hasher.finish()))
}

/// Puts the icon on screen: the Dock on macOS, the window and taskbar icon elsewhere.
fn apply(app: &AppHandle, png: Vec<u8>) {
    #[cfg(target_os = "macos")]
    {
        use objc2::{msg_send, runtime::AnyObject};
        let _ = app.run_on_main_thread(move || unsafe {
            let data: *mut AnyObject =
                msg_send![objc2::class!(NSData), dataWithBytes: png.as_ptr().cast::<std::ffi::c_void>(), length: png.len()];
            let image: *mut AnyObject = msg_send![objc2::class!(NSImage), alloc];
            let image: *mut AnyObject = msg_send![image, initWithData: data];
            if image.is_null() {
                return;
            }
            let shared: *mut AnyObject = msg_send![objc2::class!(NSApplication), sharedApplication];
            let _: () = msg_send![shared, setApplicationIconImage: image];
            let _: () = msg_send![image, release];
        });
    }
    #[cfg(not(target_os = "macos"))]
    {
        let Ok(pixmap) = resvg::tiny_skia::Pixmap::decode_png(&png) else { return };
        // tiny-skia holds premultiplied alpha; the window icon wants straight alpha.
        let rgba: Vec<u8> = pixmap
            .pixels()
            .iter()
            .flat_map(|p| {
                let c = p.demultiply();
                [c.red(), c.green(), c.blue(), c.alpha()]
            })
            .collect();
        if let Some(window) = app.get_webview_window("main") {
            let _ = window.set_icon(tauri::image::Image::new_owned(rgba, pixmap.width(), pixmap.height()));
        }
    }
}

const MAX_COVER_BYTES: usize = 5 * 1024 * 1024;

fn trusted_cover_url(url: &str) -> bool {
    let Ok(url) = reqwest::Url::parse(url) else { return false };
    let host = url.host_str().unwrap_or_default();
    url.scheme() == "https" && (host == "image.tmdb.org" || host == "archive.org" || host.ends_with(".archive.org"))
}

/// Downloads a cover from a trusted image host, capped in size, and only if it is a JPEG or PNG.
async fn fetch_cover(http: &reqwest::Client, url: &str) -> anyhow::Result<Vec<u8>> {
    anyhow::ensure!(trusted_cover_url(url), "untrusted cover host");
    let mut res = http.get(url).send().await?.error_for_status()?;
    anyhow::ensure!(res.content_length().is_none_or(|n| n <= MAX_COVER_BYTES as u64), "cover too large");
    let mut bytes = Vec::new();
    while let Some(chunk) = res.chunk().await? {
        bytes.extend_from_slice(&chunk);
        anyhow::ensure!(bytes.len() <= MAX_COVER_BYTES, "cover too large");
    }
    anyhow::ensure!(bytes.starts_with(&[0xFF, 0xD8]) || bytes.starts_with(b"\x89PNG"), "cover is not a JPEG or PNG");
    Ok(bytes)
}

async fn icon_png(app: &AppHandle, style: &'static Style, poster: Option<String>) -> anyhow::Result<Vec<u8>> {
    let dir = app.path().app_cache_dir()?;
    let file = cache_file(&dir, style, poster.as_deref());
    if let Ok(png) = std::fs::read(&file) {
        return Ok(png);
    }
    let cover = match &poster {
        Some(url) => {
            let http = app.state::<AppState>().http.clone();
            fetch_cover(&http, url).await.ok()
        }
        None => None,
    };
    // A poster that can't be fetched gives the plain disc, and is not cached under the poster's key.
    let file = if cover.is_some() { file } else { cache_file(&dir, style, None) };
    if let Ok(png) = std::fs::read(&file) {
        return Ok(png);
    }
    let png = tokio::task::spawn_blocking(move || {
        let svg = build_svg(style, cover.as_deref());
        anyhow::Ok(render(&svg, SIZE)?.encode_png()?)
    })
    .await??;
    if let Ok(entries) = std::fs::read_dir(&dir) {
        for entry in entries.flatten() {
            if entry.file_name().to_string_lossy().starts_with("disc-icon-") {
                let _ = std::fs::remove_file(entry.path());
            }
        }
    }
    let _ = std::fs::create_dir_all(&dir);
    let _ = std::fs::write(&file, &png);
    Ok(png)
}

/// Renders and applies the icon for the chosen style. `poster` is the cover to print; without one the
/// last-watched title's cover is used, and without that the plain disc.
pub async fn refresh(app: AppHandle, poster: Option<String>) {
    let _busy = BUSY.lock().await;
    let (style, poster) = {
        let state = app.state::<AppState>();
        let conn = state.db.lock().unwrap();
        (style_for(&style_setting(&conn)), poster.or_else(|| db::last_watched_poster(&conn).ok().flatten()))
    };
    match icon_png(&app, style, poster).await {
        Ok(png) => apply(&app, png),
        Err(e) => eprintln!("disc icon: {e:#}"),
    }
}

/// At launch: apply the icon now, then again shortly after in case startup overwrites the Dock icon.
pub async fn apply_at_launch(app: AppHandle) {
    let state = app.state::<AppState>();
    let (style, poster) = {
        let conn = state.db.lock().unwrap();
        (style_for(&style_setting(&conn)), db::last_watched_poster(&conn).ok().flatten())
    };
    let Ok(png) = icon_png(&app, style, poster).await else { return };
    for wait in [0, 300, 700] {
        tokio::time::sleep(Duration::from_millis(wait)).await;
        apply(&app, png.clone());
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn cover() -> Vec<u8> {
        let mut pixmap = resvg::tiny_skia::Pixmap::new(40, 60).unwrap();
        pixmap.fill(resvg::tiny_skia::Color::from_rgba8(200, 30, 30, 255));
        pixmap.encode_png().unwrap()
    }

    #[test]
    fn every_style_renders_plain_and_with_a_cover() {
        for style in &STYLES {
            for cover in [None, Some(cover())] {
                let svg = build_svg(style, cover.as_deref());
                assert!(!svg.contains(COVER_TOKEN), "{} left the cover token in", style.id);
                let pixmap = render(&svg, 64).unwrap();
                assert!(pixmap.pixel(32, 32).unwrap().alpha() > 0, "{} has an empty centre", style.id);
            }
        }
    }

    #[test]
    fn unknown_style_falls_back_to_the_default() {
        assert_eq!(style_for("nope").id, DEFAULT_STYLE);
    }
}
