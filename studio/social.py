"""Render social previews from the published photographs and official brand assets."""

import io

from PIL import Image, ImageCms, ImageDraw, ImageFont, ImageOps

WIDTH, HEIGHT = 1200, 630
RESAMPLE = Image.Resampling.LANCZOS
SRGB = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB"))
VERSION = "editorial-v1"


class SocialCards:
    def __init__(self, assets):
        self.background = assets / "brand/aurora-desktop.webp"
        self.logo = assets / "brand/photomi-header-lockup.webp"
        self.serif = assets / "fonts/cormorant.ttf"
        self.dependencies = (self.background, self.logo, self.serif)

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

    @staticmethod
    def fit(image, source, box, frame=False):
        left, top, width, height = box
        scaled = ImageOps.contain(source, (width, height), RESAMPLE)
        x, y = left + (width - scaled.width) // 2, top + (height - scaled.height) // 2
        if frame:
            right, bottom = x + scaled.width, y + scaled.height
            draw = ImageDraw.Draw(image)
            draw.rectangle((x-4, y-4, right+3, bottom+3), fill="#fbfcff", outline="#c5d0e7")
        image.paste(scaled, (x, y), scaled)
        return x, y, scaled.width, scaled.height

    def render(self, layout, paths):
        sky = ImageOps.fit(self.source(self.background).convert("RGB"), (WIDTH, HEIGHT), RESAMPLE,
                           centering=(.5, .25))
        image = Image.blend(sky, Image.new("RGB", sky.size, "#eef2ff"), .35)
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((25, 24, 1174, 605), radius=24, outline="#f9fbff", width=2)
        draw.rounded_rectangle((31, 30, 1168, 599), radius=20, outline="#c3cee6", width=1)
        logo = self.source(self.logo)
        photos = [self.source(path) for path in paths]
        if layout == "home" and len(photos) == 4:
            self.fit(image, photos[0], (53, 52, 398, 526), True)
            self.fit(image, logo, (482, 52, 658, 109))
            font = ImageFont.truetype(str(self.serif), 53)
            draw.text((811, 198), "The World Through My Lens.", font=font,
                      anchor="mm", fill="#263e59")
            draw.line((499, 235, 1124, 235), fill="#aabbd6")
            for photo, box in zip(photos[1:], ((475, 264, 234, 296),
                                                (724, 258, 411, 192),
                                                (768, 462, 367, 116))):
                self.fit(image, photo, box, True)
        elif len(photos) >= 3:
            # A wide lead photograph and a vertical diptych, all uncropped.
            self.fit(image, photos[0], (49, 53, 720, 474), True)
            self.fit(image, photos[1], (792, 54, 356, 232), True)
            self.fit(image, photos[2], (792, 297, 356, 230), True)
            self.fit(image, logo, (473, 544, 254, 43))
        elif photos:
            photo = photos[0]
            ratio = photo.width / photo.height
            if layout == "capsule":
                self.fit(image, photo, (347, 39, 506, 496))
            elif ratio >= 1.18:
                self.fit(image, photo, (48, 47, 1104, 485), True)
            elif ratio >= .87:
                self.fit(image, photo, (298, 42, 604, 498), True)
            else:
                self.fit(image, photo, (356, 39, 488, 505), True)
            self.fit(image, logo, (485, 551, 230, 39))
        else:
            # Contact and empty collections use the official wordmark as the focal point.
            self.fit(image, logo, (300, 206, 600, 180))
            draw.line((493, 414, 707, 414), fill="#aabbd6")
        out = io.BytesIO()
        image.save(out, "JPEG", quality=88, optimize=True, icc_profile=SRGB.tobytes())
        return out.getvalue()
