"""Render social previews from the published photographs and official brand assets."""

import io

from PIL import Image, ImageCms, ImageFilter, ImageOps

WIDTH, HEIGHT = 1200, 630
RESAMPLE = Image.Resampling.LANCZOS
SRGB = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB"))
VERSION = "poster-v3"


class SocialCards:
    def __init__(self, assets):
        self.background = assets / "brand/aurora-desktop.webp"
        self.logo = assets / "brand/photomi-header-lockup.webp"
        self.dependencies = (self.background, self.logo)

    @staticmethod
    def source(path):
        with Image.open(path) as raw:
            image = ImageOps.exif_transpose(raw).convert("RGBA")
            profile = raw.info.get("icc_profile")
            if profile:
                rgb = ImageCms.profileToProfile(image.convert("RGB"), io.BytesIO(profile), SRGB)
                rgb.putalpha(image.getchannel("A"))
                image = rgb
            return image

    def signature(self, canvas):
        mark = ImageOps.contain(self.source(self.logo), (180, 50), RESAMPLE)
        x, y = 30, HEIGHT - mark.height - 30
        alpha = mark.getchannel("A")
        # Keep the original lockup legible with a small, alpha-shaped shadow.
        shadow = Image.new("L", canvas.size)
        shadow.paste(alpha, (x, y + 2))
        shadow = shadow.filter(ImageFilter.GaussianBlur(2)).point(lambda value: value * .55)
        canvas.paste("#12192c", (0, 0, WIDTH, HEIGHT), shadow)
        canvas.paste(mark, (x, y), alpha)

    @staticmethod
    def poster(photo, work_key):
        ratio = photo.width / photo.height
        # Limit vertical cropping on tall originals. Extend only the edge colours
        # into the bleed, keeping a single sharp image in the centre.
        display_width = min(WIDTH, round(HEIGHT * ratio / .72)) if ratio < 1.15 else WIDTH
        # Full-bleed details for subjects whose face or silhouette fits a wide frame.
        focus = .46
        focal_points = {"ph-71007601650d": .33, "ph-4cb3849e4512": .29}
        for pid, focal_y in focal_points.items():
            if work_key == pid or work_key.startswith(pid + "-"):
                display_width, focus = WIDTH, focal_y
                break
        hero = ImageOps.fit(photo, (display_width, HEIGHT), RESAMPLE, centering=(.5, focus))
        left = (WIDTH-display_width)//2
        canvas = Image.new("RGB", (WIDTH, HEIGHT))
        if left:
            for edge, span, x in ((0, left, 0), (hero.width-1, WIDTH-display_width-left, left+display_width)):
                strip = hero.crop((edge, 0, edge+1, HEIGHT)).resize((span, HEIGHT))
                canvas.paste(strip.filter(ImageFilter.GaussianBlur(38)), (x, 0))
        canvas.paste(hero, (left, 0))
        return canvas

    def render(self, layout, paths):
        photos = [self.source(path) for path in paths]
        if photos and layout != "capsule":
            if len(photos) == 1:
                image = self.poster(photos[0], paths[0].parent.name)
            else:
                image = ImageOps.fit(self.source(self.background), (WIDTH, HEIGHT), RESAMPLE).convert("RGB")
                # Full-height lead, narrow crystal gutters, unequal companion panels.
                if len(photos) >= 4:
                    boxes = [(0,0,445,630),(450,0,770,630),(775,0,1200,357),(775,362,1200,630)]
                elif len(photos) == 3:
                    split = 548 if photos[0].width < photos[0].height else 722
                    boxes = [(0,0,split,630),(split+5,0,1200,348),(split+5,353,1200,630)]
                else:
                    boxes = [(0,0,653,630),(658,0,1200,630)]
                for photo, (x,y,right,bottom) in zip(photos, boxes):
                    image.paste(ImageOps.fit(photo, (right-x,bottom-y), RESAMPLE), (x,y))
            self.signature(image)
        else:
            image = ImageOps.fit(self.source(self.background), (WIDTH, HEIGHT), RESAMPLE).convert("RGB")
            if photos:
                machine = ImageOps.contain(photos[0], (600, 594), RESAMPLE)
                image.paste(machine, ((WIDTH-machine.width)//2,(HEIGHT-machine.height)//2), machine)
                self.signature(image)
            else:
                logo = ImageOps.contain(self.source(self.logo), (556, 155), RESAMPLE)
                image.paste(logo, ((WIDTH-logo.width)//2,(HEIGHT-logo.height)//2), logo)
        out = io.BytesIO()
        image.save(out, "JPEG", quality=89, optimize=True, icc_profile=SRGB.tobytes())
        return out.getvalue()
