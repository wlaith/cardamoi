import math

POD = "M0 79.326C0 35.516 59.269 0 132.38 0C199.733 0 255.338 30.141 263.68 69.141L171.141 69.141C167.506 69.141 164.308 66.492 163.41 62.735C158.855 43.693 146.682 30.068 132.38 30.068C114.186 30.068 99.436 52.121 99.436 79.326C99.436 106.531 114.186 128.585 132.38 128.585C146.682 128.585 158.855 114.959 163.41 95.917C164.308 92.161 167.506 89.511 171.141 89.511L263.68 89.511C255.338 128.511 199.733 158.652 132.38 158.652C59.269 158.652 0 123.137 0 79.326Z"
GLOBE = open("globe_path.txt").read().strip()
WORD = open("word_path.txt").read().strip()

# brand tokens
INK, PAPER, RED, REDDEEP, ULTRA, HUSK = "#141414", "#f1eee8", "#ff2d1a", "#b5170a", "#2230d9", "#d3d8a8"

VARIANTS = {
    "ink": dict(tint=INK, back=0.62, front=0.50, frost=0.10, field=RED, fg=INK, mark=INK, num=INK, dots=INK, ring=INK,
                rimlight=0.35, label="SMOKED INK"),
    "red": dict(tint=RED, back=0.55, front=0.38, frost=0.10, field=PAPER, fg=INK, mark=INK, num=INK, dots=RED, ring=INK,
                rimlight=0.5, label="POD RED"),
    "paper": dict(tint="#f4f2ec", back=0.45, front=0.58, frost=0.22, field=INK, fg=PAPER, mark=RED, num=RED, dots=RED, ring=PAPER,
                  rimlight=0.9, label="FROSTED PAPER"),
    "ultramarine": dict(tint=ULTRA, back=0.55, front=0.40, frost=0.10, field=HUSK, fg=INK, mark=INK, num=INK, dots=RED, ring=INK,
                        rimlight=0.5, label="ULTRAMARINE"),
}

CX, CY, R = 530, 512, 336          # disc
HUB_OPEN = 118
WIN = (767, 512, 72, 108)          # seed window ellipse on shutter (cx, cy, rx, ry) ~ mark opening 65.89:98.52
SH = (652, 286, 236, 452)          # shutter x, y, w, h
LB = (176, 180, 224, 664)          # label x, y, w, h (inside the squircle rim)

# Apple's macOS icon shape: an 824 px body with continuous (squircle) corners of radius 185.4.
BODY_R = 185.4

def squircle(x, y, w, h, r):
    """Rounded rect with Apple's continuous corners, as an SVG path."""
    k = [1.52866483, 1.08849323, 0.86840689, 0.63149399, 0.07491100, 0.37282392, 0.16905899]
    a, b, c, d, e, f, g = (r * n for n in k)
    R, B = x + w, y + h
    return (f"M{x+a:.2f} {y} H{R-a:.2f} "
            f"C{R-b:.2f} {y} {R-c:.2f} {y} {R-d:.2f} {y+e:.2f} "
            f"C{R-f:.2f} {y+g:.2f} {R-g:.2f} {y+f:.2f} {R-e:.2f} {y+d:.2f} "
            f"C{R} {y+c:.2f} {R} {y+b:.2f} {R} {y+a:.2f} V{B-a:.2f} "
            f"C{R} {B-b:.2f} {R} {B-c:.2f} {R-e:.2f} {B-d:.2f} "
            f"C{R-g:.2f} {B-f:.2f} {R-f:.2f} {B-g:.2f} {R-d:.2f} {B-e:.2f} "
            f"C{R-c:.2f} {B} {R-b:.2f} {B} {R-a:.2f} {B} H{x+a:.2f} "
            f"C{x+b:.2f} {B} {x+c:.2f} {B} {x+d:.2f} {B-e:.2f} "
            f"C{x+f:.2f} {B-g:.2f} {x+g:.2f} {B-f:.2f} {x+e:.2f} {B-d:.2f} "
            f"C{x} {B-c:.2f} {x} {B-b:.2f} {x} {B-a:.2f} V{y+a:.2f} "
            f"C{x} {y+b:.2f} {x} {y+c:.2f} {x+e:.2f} {y+d:.2f} "
            f"C{x+g:.2f} {y+f:.2f} {x+f:.2f} {y+g:.2f} {x+d:.2f} {y+e:.2f} "
            f"C{x+c:.2f} {y} {x+b:.2f} {y} {x+a:.2f} {y} Z")

BODY = squircle(100, 100, 824, 824, BODY_R)

def hsl(h, s, l):
    import colorsys
    r, g, b = colorsys.hls_to_rgb(h % 1, l, s)
    return "#%02x%02x%02x" % (int(r*255), int(g*255), int(b*255))

def rainbow(cx, cy, r0, r1, axis, n=120, peak=0.85):
    out = []
    for i in range(n):
        a0 = 2*math.pi*i/n; a1 = 2*math.pi*(i+1.15)/n
        am = (a0+a1)/2
        w = max(0.0, math.cos(2*(am-axis)))**4
        if w < 0.02: continue
        hue = (am*2/(2*math.pi)) * 1.0 + 0.0
        # hue cycles quickly across each lobe like real diffraction
        hue = ((am-axis) % math.pi) / math.pi * 1.6
        col = hsl(hue, 1.0, 0.62)
        p = (f"M{cx+r0*math.cos(a0):.1f} {cy+r0*math.sin(a0):.1f} L{cx+r1*math.cos(a0):.1f} {cy+r1*math.sin(a0):.1f} "
             f"A{r1} {r1} 0 0 1 {cx+r1*math.cos(a1):.1f} {cy+r1*math.sin(a1):.1f} "
             f"L{cx+r0*math.cos(a1):.1f} {cy+r0*math.sin(a1):.1f} A{r0} {r0} 0 0 0 {cx+r0*math.cos(a0):.1f} {cy+r0*math.sin(a0):.1f}Z")
        out.append(f'<path d="{p}" fill="{col}" opacity="{w*peak:.3f}"/>')
    return "\n".join(out)

def grooves(cx, cy, r0, r1, step=2.6):
    out = []; r = r0; i = 0
    while r < r1:
        col, op = ("#ffffff", 0.07) if i % 2 == 0 else ("#000000", 0.06)
        if i % 9 == 0: op *= 2.2
        out.append(f'<circle cx="{cx}" cy="{cy}" r="{r:.1f}" fill="none" stroke="{col}" stroke-opacity="{op:.3f}" stroke-width="1.1"/>')
        r += step; i += 1
    return "\n".join(out)

COVER_TOKEN = "__CARDAMOI_COVER__"

def disc(id_, cover=False):
    art = ""
    if cover:
        art = f'''
    <!-- COVER SLOT: replace {COVER_TOKEN} with a data: URI (image/jpeg or image/png) of the last-watched cover -->
    <image id="cover" href="{COVER_TOKEN}" x="{CX-R}" y="{CY-R}" width="{2*R}" height="{2*R}" preserveAspectRatio="xMidYMid slice" clip-path="url(#discClip)"/>
    <circle cx="{CX}" cy="{CY}" r="{R}" fill="url(#discSheen)" opacity="0.55"/>'''
    base = f'''
    <circle cx="{CX}" cy="{CY}" r="{R}" fill="url(#discBase)"/>
    <circle cx="{CX}" cy="{CY}" r="{R}" fill="url(#discSheen)"/>''' if not cover else art
    rb_op = "1" if not cover else "0.35"
    return f'''
  <g id="{id_}">
    <circle cx="{CX}" cy="{CY}" r="{R+4}" fill="#e7ecef" opacity="0.55"/>
    {base}
    <g filter="url(#rbBlur)" opacity="{rb_op}">{rainbow(CX, CY, 128, R-6, math.radians(-38))}</g>
    {grooves(CX, CY, 132, R-8)}
    <circle cx="{CX}" cy="{CY}" r="{R-7}" fill="none" stroke="#2c3035" stroke-width="3" opacity="0.55"/>
    <circle cx="{CX}" cy="{CY}" r="{R-1}" fill="none" stroke="#ffffff" stroke-width="2" opacity="0.6"/>
    <circle cx="{CX}" cy="{CY}" r="128" fill="url(#clearRing)"/>
    <circle cx="{CX}" cy="{CY}" r="128" fill="none" stroke="#ffffff" stroke-opacity="0.7" stroke-width="1.5"/>
  </g>'''

def hub():
    return f'''
  <g>
    <circle cx="{CX}" cy="{CY}" r="{HUB_OPEN}" fill="#0b0b0b" opacity="0.18"/>
    <circle cx="{CX}" cy="{CY+3}" r="84" fill="#000" opacity="0.35" filter="url(#blur4)"/>
    <circle cx="{CX}" cy="{CY}" r="82" fill="url(#hubMetal)"/>
    {grooves(CX, CY, 30, 80, 1.6)}
    <path d="M{CX} {CY} L{CX-82*math.cos(math.radians(30)):.1f} {CY-82*math.sin(math.radians(30)):.1f} A82 82 0 0 1 {CX-82*math.cos(math.radians(70)):.1f} {CY-82*math.sin(math.radians(70)):.1f} Z" fill="#ffffff" opacity="0.38" filter="url(#blur4)"/>
    <path d="M{CX} {CY} L{CX+82*math.cos(math.radians(30)):.1f} {CY+82*math.sin(math.radians(30)):.1f} A82 82 0 0 1 {CX+82*math.cos(math.radians(70)):.1f} {CY+82*math.sin(math.radians(70)):.1f} Z" fill="#ffffff" opacity="0.25" filter="url(#blur4)"/>
    <circle cx="{CX}" cy="{CY}" r="82" fill="none" stroke="url(#ringLight)" stroke-width="3"/>
    <circle cx="{CX}" cy="{CY}" r="44" fill="none" stroke="#6f767c" stroke-width="2" opacity="0.6"/>
    <circle cx="{CX}" cy="{CY}" r="44" fill="none" stroke="#ffffff" stroke-width="1" opacity="0.7" transform="translate(0 1.5)"/>
    <circle cx="{CX}" cy="{CY}" r="21" fill="#1a1c1e"/>
    <circle cx="{CX}" cy="{CY}" r="21" fill="url(#holeShade)"/>
    <circle cx="{CX}" cy="{CY}" r="21" fill="none" stroke="#e9edf0" stroke-width="2" opacity="0.9"/>
  </g>'''

def label(v):
    x, y, w, h = LB
    fg, field = v["fg"], v["field"]
    # globe emblem
    gs = 150 / 448.886
    gx, gy = x + (w - 150) / 2, y + 66
    # wordmark
    ws = 196 / 405.3
    wx, wy = x + (w - 196) / 2, gy + 150 + 34
    slot_h = 150 * (158.652/263.68) / 1.725 / 8  # slot rule = 1/8 of pod height inside globe
    return f'''
  <g filter="url(#stickerShadow)">
    <rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{field}"/>
  </g>
  <g clip-path="url(#labelClip)">
    <rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{field}"/>
    <path transform="translate({gx:.2f} {gy}) scale({gs:.5f})" d="{GLOBE}" fill="{v['mark']}"/>
    <path transform="translate({wx:.2f} {wy:.2f}) scale({ws:.5f})" d="{WORD}" fill="{fg}"/>
    <rect x="{x}" y="{wy+77.5*ws+34:.1f}" width="{w}" height="{max(slot_h*2.2,6):.1f}" fill="{fg}"/>
    <!-- paper + lamination -->
    <rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#808080" filter="url(#paperGrain)" opacity="0.9" style="mix-blend-mode:overlay"/>
    <rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#laminate)"/>
    <rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#labelShade)"/>
  </g>
  <rect x="{x+0.75}" y="{y+0.75}" width="{w-1.5}" height="{h-1.5}" fill="none" stroke="#ffffff" stroke-opacity="0.45" stroke-width="1.5"/>
  <path d="M{x} {y+h} H{x+w} V{y}" fill="none" stroke="#000" stroke-opacity="0.25" stroke-width="1.5"/>'''

def shutter():
    x, y, w, h = SH
    cx, cy, rx, ry = WIN
    hole = f"M{cx-rx} {cy} A{rx} {ry} 0 1 0 {cx+rx} {cy} A{rx} {ry} 0 1 0 {cx-rx} {cy}Z"
    body = f"M{x} {y} H{x+w} V{y+h} H{x} Z {hole}"
    tri = f"M{x+w/2-48} {y+46} l9 -14 l9 14 Z"
    return f'''
  <!-- recess the shutter rides in -->
  <rect x="{x-10}" y="{y-10}" width="{w+20}" height="{h+20}" rx="6" fill="#000" opacity="0.16" filter="url(#blur4)"/>
  <g filter="url(#metalShadow)">
    <path d="{body}" fill-rule="evenodd" fill="url(#metalBase)"/>
  </g>
  <g clip-path="url(#shutterClip)">
    <rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#metalBands)"/>
    <rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#888" filter="url(#brushed)"/>
    <rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#metalSweep)"/>
    <!-- stamped details -->
    <path d="{tri}" fill="#3c4146" opacity="0.75"/>
    <rect x="{x+22}" y="{y+h-52}" width="{w-44}" height="10" rx="5" fill="#5c6166" opacity="0.5"/>
    <rect x="{x+22}" y="{y+h-51}" width="{w-44}" height="10" rx="5" fill="none" stroke="#fff" stroke-opacity="0.6" stroke-width="1"/>
    <!-- window lip: rolled metal edge -->
    <ellipse cx="{cx}" cy="{cy}" rx="{rx+7}" ry="{ry+7}" fill="none" stroke="url(#lipGrad)" stroke-width="8"/>
  </g>
  <path d="{body}" fill-rule="evenodd" fill="#000" filter="url(#bevelSpec)" opacity="0.95"/>
  <rect x="{x+0.5}" y="{y+0.5}" width="{w-1}" height="{h-1}" fill="none" stroke="#ffffff" stroke-opacity="0.7"/>
  <path d="M{x} {y+h} H{x+w} V{y}" fill="none" stroke="#4a4f54" stroke-opacity="0.8" stroke-width="1.5"/>
  <!-- glass-like inner shadow on the disc seen through the seed window -->
  <ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#winShade)"/>
  <ellipse cx="{cx}" cy="{cy}" rx="{rx-0.5}" ry="{ry-0.5}" fill="none" stroke="#1d2024" stroke-width="2.5" opacity="0.7"/>'''

def svg(key, v, cover=False):
    x, y, w, h = SH
    cx, cy, rx, ry = WIN
    lx, ly, lw, lh = LB
    tint = v["tint"]
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1024 1024" width="1024" height="1024">
<title>cardamoi mini-disc app icon ({v['label'].lower()})</title>
<defs>
  <clipPath id="bodyClip"><path d="{BODY}"/></clipPath>
  <clipPath id="discClip"><circle cx="{CX}" cy="{CY}" r="{R}"/></clipPath>
  <clipPath id="labelClip"><rect x="{lx}" y="{ly}" width="{lw}" height="{lh}"/></clipPath>
  <clipPath id="shutterClip"><path d="M{x} {y} H{x+w} V{y+h} H{x} Z M{cx-rx} {cy} A{rx} {ry} 0 1 0 {cx+rx} {cy} A{rx} {ry} 0 1 0 {cx-rx} {cy}Z" clip-rule="evenodd"/></clipPath>
  <mask id="frontMask" maskUnits="userSpaceOnUse" x="0" y="0" width="1024" height="1024">
    <path d="{BODY}" fill="#fff"/>
    <circle cx="{CX}" cy="{CY}" r="{HUB_OPEN}" fill="#000"/>
    <ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#000"/>
  </mask>

  <radialGradient id="discBase" cx="{CX}" cy="{CY}" r="{R}" gradientUnits="userSpaceOnUse">
    <stop offset="0.36" stop-color="#d9dee2"/>
    <stop offset="0.55" stop-color="#aab1b8"/>
    <stop offset="0.78" stop-color="#c3c9ce"/>
    <stop offset="0.97" stop-color="#8d949b"/>
    <stop offset="1" stop-color="#b9c0c6"/>
  </radialGradient>
  <linearGradient id="discSheen" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#ffffff" stop-opacity="0.55"/>
    <stop offset="0.32" stop-color="#ffffff" stop-opacity="0.05"/>
    <stop offset="0.5" stop-color="#3a4048" stop-opacity="0.35"/>
    <stop offset="0.68" stop-color="#ffffff" stop-opacity="0.08"/>
    <stop offset="1" stop-color="#ffffff" stop-opacity="0.45"/>
  </linearGradient>
  <radialGradient id="clearRing" cx="{CX}" cy="{CY}" r="128" gradientUnits="userSpaceOnUse">
    <stop offset="0.6" stop-color="#eef3f6" stop-opacity="0.15"/>
    <stop offset="0.95" stop-color="#ffffff" stop-opacity="0.55"/>
    <stop offset="1" stop-color="#9aa3aa" stop-opacity="0.6"/>
  </radialGradient>
  <radialGradient id="hubMetal" cx="0.42" cy="0.38" r="0.7">
    <stop offset="0" stop-color="#f4f6f8"/>
    <stop offset="0.45" stop-color="#c2c8cd"/>
    <stop offset="0.8" stop-color="#8e959b"/>
    <stop offset="1" stop-color="#b8bec3"/>
  </radialGradient>
  <linearGradient id="ringLight" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#5b6268"/>
  </linearGradient>
  <radialGradient id="holeShade" cx="0.5" cy="0.35" r="0.6">
    <stop offset="0" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.6"/>
  </radialGradient>

  <linearGradient id="metalBase" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#e3e6e8"/><stop offset="1" stop-color="#a9aeb3"/>
  </linearGradient>
  <linearGradient id="metalBands" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#eef0f2"/>
    <stop offset="0.18" stop-color="#c9cdd1"/>
    <stop offset="0.34" stop-color="#f3f5f6"/>
    <stop offset="0.52" stop-color="#a7adb2"/>
    <stop offset="0.7" stop-color="#dde0e3"/>
    <stop offset="0.86" stop-color="#b4b9bd"/>
    <stop offset="1" stop-color="#8f959a"/>
  </linearGradient>
  <linearGradient id="metalSweep" x1="0" y1="0" x2="1" y2="0.3">
    <stop offset="0" stop-color="#ffffff" stop-opacity="0"/>
    <stop offset="0.45" stop-color="#ffffff" stop-opacity="0.35"/>
    <stop offset="0.55" stop-color="#ffffff" stop-opacity="0"/>
    <stop offset="1" stop-color="#000000" stop-opacity="0.12"/>
  </linearGradient>
  <linearGradient id="lipGrad" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#6c7277"/><stop offset="0.5" stop-color="#f6f8f9"/><stop offset="1" stop-color="#ffffff"/>
  </linearGradient>
  <radialGradient id="winShade" cx="0.5" cy="0.3" r="0.75">
    <stop offset="0.6" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity="0.45"/>
  </radialGradient>

  <linearGradient id="laminate" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#ffffff" stop-opacity="0.32"/>
    <stop offset="0.28" stop-color="#ffffff" stop-opacity="0.04"/>
    <stop offset="0.29" stop-color="#ffffff" stop-opacity="0.0"/>
    <stop offset="1" stop-color="#ffffff" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="labelShade" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#000" stop-opacity="0.06"/>
    <stop offset="0.12" stop-color="#000" stop-opacity="0"/>
    <stop offset="0.9" stop-color="#000" stop-opacity="0"/>
    <stop offset="1" stop-color="#000" stop-opacity="0.08"/>
  </linearGradient>

  <linearGradient id="tintFront" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="{tint}" stop-opacity="{v['front']*0.8:.2f}"/>
    <stop offset="1" stop-color="{tint}" stop-opacity="{min(1, v['front']*1.25):.2f}"/>
  </linearGradient>
  <linearGradient id="gloss" x1="0" y1="0" x2="0.6" y2="1">
    <stop offset="0" stop-color="#ffffff" stop-opacity="0.42"/>
    <stop offset="0.4" stop-color="#ffffff" stop-opacity="0.06"/>
    <stop offset="1" stop-color="#ffffff" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="rimGrad" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#ffffff" stop-opacity="{v['rimlight']}"/>
    <stop offset="0.5" stop-color="#ffffff" stop-opacity="0.08"/>
    <stop offset="1" stop-color="#000000" stop-opacity="0.35"/>
  </linearGradient>

  <filter id="blur4" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="4"/></filter>
  <filter id="rbBlur" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="7"/></filter>
  <filter id="drop" x="-25%" y="-25%" width="150%" height="150%">
    <feGaussianBlur in="SourceAlpha" stdDeviation="26" result="a"/>
    <feOffset in="a" dy="26" result="ao"/>
    <feComponentTransfer in="ao" result="as"><feFuncA type="linear" slope="0.42"/></feComponentTransfer>
    <feGaussianBlur in="SourceAlpha" stdDeviation="3" result="c"/>
    <feOffset in="c" dy="4" result="co"/>
    <feComponentTransfer in="co" result="cs"><feFuncA type="linear" slope="0.35"/></feComponentTransfer>
    <feMerge><feMergeNode in="as"/><feMergeNode in="cs"/></feMerge>
  </filter>
  <filter id="stickerShadow" x="-10%" y="-10%" width="120%" height="120%">
    <feDropShadow dx="1.5" dy="2.5" stdDeviation="2.5" flood-color="#000" flood-opacity="0.35"/>
  </filter>
  <filter id="metalShadow" x="-10%" y="-10%" width="120%" height="120%">
    <feDropShadow dx="0" dy="4" stdDeviation="4" flood-color="#000" flood-opacity="0.4"/>
  </filter>
  <filter id="bevelSpec" x="-5%" y="-5%" width="110%" height="110%">
    <feGaussianBlur in="SourceAlpha" stdDeviation="3" result="b"/>
    <feSpecularLighting in="b" surfaceScale="3" specularConstant="0.9" specularExponent="22" lighting-color="#ffffff" result="s">
      <feDistantLight azimuth="235" elevation="38"/>
    </feSpecularLighting>
    <feComposite in="s" in2="SourceAlpha" operator="in"/>
  </filter>
  <filter id="shellSpec" x="0" y="0" width="100%" height="100%">
    <feGaussianBlur in="SourceAlpha" stdDeviation="9" result="b"/>
    <feSpecularLighting in="b" surfaceScale="6" specularConstant="1.1" specularExponent="30" lighting-color="#ffffff" result="s">
      <feDistantLight azimuth="235" elevation="35"/>
    </feSpecularLighting>
    <feComposite in="s" in2="SourceAlpha" operator="in"/>
  </filter>
  <filter id="frost" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="3" seed="7" result="n"/>
    <feColorMatrix in="n" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 {v['frost']*1.6:.3f} -{v['frost']*0.45:.3f}"/>
    <feComposite in2="SourceGraphic" operator="in"/>
  </filter>
  <filter id="paperGrain" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency="0.65" numOctaves="4" seed="3"/>
    <feColorMatrix values="0.33 0.33 0.33 0 0  0.33 0.33 0.33 0 0  0.33 0.33 0.33 0 0  0 0 0 0 0.16"/>
    <feComposite in2="SourceGraphic" operator="in"/>
  </filter>
  <filter id="brushed" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency="0.004 0.75" numOctaves="3" seed="11"/>
    <feColorMatrix values="0.33 0.33 0.33 0 0  0.33 0.33 0.33 0 0  0.33 0.33 0.33 0 0  0 0 0 0 0.42"/>
    <feComposite in2="SourceGraphic" operator="in"/>
  </filter>
</defs>

<!-- shadow on the desk -->
<path d="{BODY}" fill="#000" filter="url(#drop)"/>

<g clip-path="url(#bodyClip)">
  <!-- back half of the shell -->
  <rect x="100" y="100" width="824" height="824" fill="#e9ecee"/>
  <rect x="100" y="100" width="824" height="824" fill="{tint}" opacity="{v['back']}"/>
  <!-- molded ribs on the inside of the back half -->
  <g stroke="#000" stroke-opacity="0.12" stroke-width="3" fill="none">
    <circle cx="{CX}" cy="{CY}" r="{R+14}"/>
    <path d="M128 320 V704 M896 380 V620"/>
  </g>
  {disc("discG", cover)}
  {hub()}

  <!-- front half of the shell: tinted, frosted, with openings at the hub and the seed window -->
  <g mask="url(#frontMask)">
    <rect x="100" y="100" width="824" height="824" fill="url(#tintFront)"/>
    <rect x="100" y="100" width="824" height="824" fill="#fff" filter="url(#frost)"/>
    <rect x="100" y="100" width="824" height="824" fill="#fff" opacity="{v['frost']*0.6:.3f}"/>
  </g>
  <!-- molded hub opening -->
  <circle cx="{CX}" cy="{CY}" r="{HUB_OPEN}" fill="none" stroke="url(#ringLight)" stroke-width="5" opacity="0.8"/>
  <circle cx="{CX}" cy="{CY}" r="{HUB_OPEN+11}" fill="none" stroke="#ffffff" stroke-opacity="0.35" stroke-width="2"/>
  <circle cx="{CX}" cy="{CY}" r="{HUB_OPEN+13}" fill="none" stroke="#000" stroke-opacity="0.18" stroke-width="2"/>

  <!-- inner molded rim of the shell -->
  <path d="{squircle(124, 124, 776, 776, BODY_R - 24)}" fill="none" stroke="#ffffff" stroke-opacity="0.5" stroke-width="2.5"/>
  <path d="{squircle(126.5, 126.5, 771, 771, BODY_R - 26.5)}" fill="none" stroke="#000" stroke-opacity="0.22" stroke-width="1.5"/>


  <!-- write-protect slider -->
  <rect x="896" y="652" width="26" height="62" rx="4" fill="#000" opacity="0.35"/>
  <rect x="900" y="656" width="20" height="30" rx="3" fill="url(#metalBase)"/>
  <rect x="900" y="656" width="20" height="30" rx="3" fill="none" stroke="#fff" stroke-opacity="0.7"/>
  <!-- side notch -->
  <rect x="908" y="320" width="16" height="40" rx="3" fill="#000" opacity="0.25"/>

  {label(v)}
  {shutter()}

  <!-- surface gloss and frosted bevel -->
  <path d="M100 100 H760 Q520 300 100 620 Z" fill="url(#gloss)"/>
  <path d="{BODY}" fill="#000" filter="url(#shellSpec)" opacity="0.9"/>
</g>
<path d="{squircle(101.5, 101.5, 821, 821, BODY_R - 1.5)}" fill="none" stroke="url(#rimGrad)" stroke-width="3"/>
</svg>'''

if __name__ == "__main__":
    import sys
    for k, v in VARIANTS.items():
        open(f"../../assets/app-icon/disc/cardamoi-md-{k}.svg", "w").write(svg(k, v))
        open(f"../../assets/app-icon/disc/cardamoi-md-{k}.cover-template.svg", "w").write(svg(k, v, True))
    print("ok")
