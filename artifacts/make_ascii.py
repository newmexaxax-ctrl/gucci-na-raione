from html import escape
from math import cos, pi
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageFilter

output = Path(__file__).parent
source = Image.open(output / 'scooter-source.jpg').convert('RGB')
columns = 112
font = ImageFont.truetype(r'C:\Windows\Fonts\consola.ttf', 22)
bold = ImageFont.truetype(r'C:\Windows\Fonts\consolab.ttf', 22)
cell_width, cell_height = 14, 26
rows = round(source.height / source.width * columns * cell_width / cell_height)
sample = source.resize((columns, rows), Image.Resampling.LANCZOS)
sample = ImageEnhance.Color(sample).enhance(1.4)
ramp = ' .,:;irsXA253hMHGS#9B&@'
margin = 36
image = Image.new('RGB', (columns * cell_width + margin * 2, rows * cell_height + margin * 2), '#101319')
draw = ImageDraw.Draw(image)
text_rows = []
highlights = []
for y in range(rows):
    text_line = []
    for x in range(columns):
        red, green, blue = sample.getpixel((x, y))
        brightness = (0.2126 * red + 0.7152 * green + 0.0722 * blue) / 255
        char = ramp[max(2, round(brightness ** 0.7 * (len(ramp) - 1)))]
        color = tuple(min(255, round(32 + channel * 1.13)) for channel in (red, green, blue))
        draw.text((margin + x * cell_width, margin + y * cell_height), char, font=font, fill=color)
        glint = blue > red * 1.4 and green > red * 1.3 and blue > 110 and 8 <= y <= 30
        delay = (x * 0.04 + y * 0.08) % 2.4
        if glint:
            highlights.append((x, y, char, color, delay))
        text_line.append(char)
    text_rows.append(''.join(text_line))

image.save(output / 'scooter-ascii.png')
frames = []
background = (16, 19, 25)
for frame in range(24):
    animated = image.copy()
    painter = ImageDraw.Draw(animated)
    for x, y, char, color, delay in highlights:
        opacity = 0.55 + 0.45 * (1 - cos(2 * pi * (frame / 10 + delay) / 2.4)) / 2
        position = (margin + x * cell_width, margin + y * cell_height)
        painter.rectangle((*position, position[0] + cell_width - 1, position[1] + cell_height - 1), fill=background)
        tint = tuple(round(base + (channel - base) * opacity) for base, channel in zip(background, color))
        painter.text(position, char, font=font, fill=tint)
    frames.append(animated.resize((image.width // 2, image.height // 2), Image.Resampling.LANCZOS))
palette = image.resize(frames[0].size).quantize(colors=192)
frames = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in frames]
frames[0].save(output / 'scooter-ascii.gif', save_all=True, append_images=frames[1:], duration=100, loop=0, disposal=1)
(output / 'scooter-ascii.txt').write_text('\n'.join(text_rows), encoding='utf-8')


def mobile_portrait(aspect):
    # Keep both wheels and the helmet in the upper half, above the 3D viewer.
    photo = source.crop((10, 0, 426, source.height))
    width, height = photo.width, round(photo.width / aspect)
    top = round(height / 4) - 202  # Midpoint of the silhouette at y=36..368.
    bottom = top + photo.height
    portrait = Image.new('RGB', (width, height))
    portrait.paste(photo.crop((0, 0, width, 12)).resize((width, top)))
    portrait.paste(photo, (0, top))
    road = source.crop((410, 210, source.width, source.height))
    portrait.paste(road.resize((width, height - bottom)), (0, bottom))
    return portrait


def desktop_landscape(aspect):
    width = 1000
    height = round(width / aspect)
    photo = source.copy()
    photo.thumbnail((round(width * 0.88), round(height * 0.88)), Image.Resampling.LANCZOS)
    left, top = (width - photo.width) // 2, (height - photo.height) // 2
    composition = Image.new('RGB', (width, height))
    composition.paste(photo.crop((0, 0, photo.width, 1)).resize((photo.width, top)), (left, 0))
    composition.paste(photo.crop((0, photo.height - 1, photo.width, photo.height)).resize((photo.width, height - top - photo.height)), (left, top + photo.height))
    composition.paste(photo, (left, top))
    composition.paste(composition.crop((left, 0, left + 1, height)).resize((left, height)), (0, 0))
    composition.paste(composition.crop((left + photo.width - 1, 0, left + photo.width, height)).resize((width - left - photo.width, height)), (left + photo.width, 0))
    composition = composition.filter(ImageFilter.GaussianBlur(9))
    composition.paste(photo, (left, top))
    return composition


def compose_ascii(aspect, columns, layout):
    mobile = layout == 'mobile'
    composition = mobile_portrait(aspect) if mobile else desktop_landscape(aspect)
    rows = round(columns * cell_width / cell_height / aspect)
    pixels = ImageEnhance.Color(composition.resize((columns, rows), Image.Resampling.LANCZOS)).enhance(1.4)
    lines = []
    cyan_columns = set()
    preview = Image.new('RGB', (columns * cell_width, rows * cell_height), '#101319')
    painter = ImageDraw.Draw(preview)
    for y in range(rows):
        line = []
        fade = max(.16, min(1, 1 - (y / rows - .41) * 5))
        for x in range(columns):
            red, green, blue = pixels.getpixel((x, y))
            glint = blue > red * 1.4 and green > red * 1.3 and blue > 110
            if mobile and glint:
                cyan_columns.add(x)
                red, green, blue = red * .12, green * 1.1, 255
            elif mobile:
                # Preserve the bright helmet and rims against cooler, darker pavement.
                if max(red, green, blue) - min(red, green, blue) < 55:
                    value = (red + green + blue) / 3
                    shine = max(0, value - 154) * 1.7
                    red, green, blue = value * .36 + shine, value * .59 + shine, value * .83 + shine
                else:
                    red, green = red * .73, green * .8
                red, green, blue = red * fade, green * fade, blue * fade
            brightness = min(1, (0.2126 * red + 0.7152 * green + 0.0722 * blue) / 255)
            char = ramp[max(2, round(brightness ** 0.7 * (len(ramp) - 1)))]
            color = tuple(min(255, round(32 + channel * 1.13)) for channel in (red, green, blue))
            delay = (x * 0.04 + y * 0.08) % 2.4
            attr = f' class="glint" style="--delay:-{delay:.2f}s;color:rgb{color}"' if glint else f' style="color:rgb{color}"'
            line.append(f'<span{attr}>{escape(char)}</span>')
            painter.text((x * cell_width, y * cell_height), char, font=bold if mobile and glint else font, fill=color)
        lines.append(''.join(line))
    if mobile:
        assert len(cyan_columns) > columns * .6, 'Голубая часть мопеда слишком мала для телефона'
        assert min(cyan_columns) > 0 and max(cyan_columns) < columns - 1, 'Мопед упирается в край кадра'
    preview.save(output / f'scooter-ascii-{layout}.png')
    return f'<pre data-layout="{layout}" role="img" aria-label="Райдер на голубом мопеде едет на заднем колесе">' + '\n'.join(lines) + '</pre>'

layouts = compose_ascii(16 / 9, 128, 'desktop') + compose_ascii(9 / 22, 72, 'mobile')
(output / 'scooter-ascii.html').write_text(f'''<!doctype html>
<html lang="ru"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Мопед — цветной ASCII</title>
<style>
*{{box-sizing:border-box}}html,body{{width:100%;height:100%;overflow:hidden}}body{{position:fixed;inset:0;margin:0;height:100dvh;display:grid;place-items:center;background:#101319}}
pre{{position:absolute;left:50%;top:50%;margin:0;padding:0;width:max-content;font-family:Consolas,"Courier New",monospace;font-size:0;line-height:26px;letter-spacing:0;white-space:pre}}
pre span{{display:inline-block;width:14px;height:26px;font-size:22px;vertical-align:top}}
pre[data-layout="mobile"]{{display:none;top:max(25%,46vw);transform-origin:50% 25%}}
pre[data-layout="mobile"] .glint{{font-weight:bold;--dim:.78}}
@media(orientation:portrait){{pre[data-layout="desktop"]{{display:none}}pre[data-layout="mobile"]{{display:block}}}}
.glint{{animation:glint 2.4s ease-in-out var(--delay) infinite}}
@keyframes glint{{0%,100%{{opacity:var(--dim,.55)}}50%{{opacity:1}}}}
@media(prefers-reduced-motion:reduce){{.glint{{animation:none}}}}
</style>{layouts}
<script>
function fitArt() {{
  for (const art of document.querySelectorAll('pre')) {{
    if (!art.offsetWidth) continue;
    const fit = Math.max(document.body.clientWidth / art.offsetWidth, document.body.clientHeight / art.offsetHeight);
    const anchor = art.dataset.layout === 'mobile' ? 25 : 50;
    art.style.transform = `translate(-50%, -${{anchor}}%) scale(${{fit * 1.0001}})`;
  }}
}}
window.addEventListener('resize', fitArt);
document.fonts.ready.then(fitArt);
fitArt();
</script></html>''', encoding='utf-8')
assert len(text_rows) == rows and all(len(line) == columns for line in text_rows)
assert Image.open(output / 'scooter-ascii.png').size == image.size
gif = Image.open(output / 'scooter-ascii.gif')
assert gif.n_frames == 24 and gif.info['loop'] == 0
gif.seek(0)
first_frame = gif.convert('RGB').tobytes()
gif.seek(12)
assert gif.convert('RGB').tobytes() != first_frame
public_art = output.parent / 'public' / 'assets' / 'scooter-ascii.html'
public_art.parent.mkdir(parents=True, exist_ok=True)
public_art.write_bytes((output / 'scooter-ascii.html').read_bytes())
print(f'Created PNG, animated GIF, HTML and TXT: {columns} columns × {rows} rows in {output}')
