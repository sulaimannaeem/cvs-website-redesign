"""Finish WebP downloads using verified Commons 1920px thumb URLs."""
import json, time, urllib.request
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

HERE = Path(__file__).parent
OUT = HERE.parent.parent / 'site/assets/img/projects-hd'
UA = {'User-Agent': 'cvs-website-redesign/1.0 (thumb download)'}

THUMBS = {
    'q-rail.webp': 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/7c/Doha_Metro_station_in_December_2019.jpg/1920px-Doha_Metro_station_in_December_2019.jpg',
    'route-2020.webp': 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b2/Expo_2020_metro_station.jpg/1920px-Expo_2020_metro_station.jpg',
    'national-museum-of-qatar.webp': 'https://upload.wikimedia.org/wikipedia/commons/thumb/c/c5/National_Museum_of_Qatar_09.jpg/1920px-National_Museum_of_Qatar_09.jpg',
    'guggenheim-museum-abu-dhabi.webp': 'https://upload.wikimedia.org/wikipedia/commons/thumb/d/d7/Guggenheim_Pavilions_at_Saadiyat_Island.jpg/1920px-Guggenheim_Pavilions_at_Saadiyat_Island.jpg',
    'louvre-museum-abu-dhabi.webp': 'https://upload.wikimedia.org/wikipedia/commons/thumb/4/4a/Visitors_Louvre_Abu_Dhabi.jpg/1920px-Visitors_Louvre_Abu_Dhabi.jpg',
    'al-thumama-stadium.webp': 'https://upload.wikimedia.org/wikipedia/commons/thumb/b/b5/Al_Thumama_Stadium_1.jpg/1920px-Al_Thumama_Stadium_1.jpg',
    'al-bayt-stadium.webp': 'https://upload.wikimedia.org/wikipedia/commons/thumb/e/e7/Al_Bayt_Stadium_2022.jpg/1920px-Al_Bayt_Stadium_2022.jpg',
    'al-janoub-stadium.webp': 'https://upload.wikimedia.org/wikipedia/commons/thumb/f/fd/28_10_2019_Visita_ao_est%C3%A1dio_de_futebol_Al_Janoub_%2848977358848%29.jpg/1920px-28_10_2019_Visita_ao_est%C3%A1dio_de_futebol_Al_Janoub_%2848977358848%29.jpg',
    'sheikh-zayed-grand-mosque-visitors-centre-plaza.webp': 'https://upload.wikimedia.org/wikipedia/commons/thumb/6/65/Abu_dhabi%2C_Moschea_dello_Sceicco_Zayed%2C_pannelli_ceramici_in_stile_tradizionale_ottomano_09.jpg/1920px-Abu_dhabi%2C_Moschea_dello_Sceicco_Zayed%2C_pannelli_ceramici_in_stile_tradizionale_ottomano_09.jpg',
    'jabal-omar-development-project.webp': 'https://upload.wikimedia.org/wikipedia/commons/thumb/9/94/Conrad_Hotel_Makkah_1.jpg/1920px-Conrad_Hotel_Makkah_1.jpg',
    'amazon-data-center-dubai.webp': 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/7a/Amazon_AWS_us-west-2_beach_AZ.jpg/1920px-Amazon_AWS_us-west-2_beach_AZ.jpg',
}


def to_card(data):
    im = ImageOps.exif_transpose(Image.open(BytesIO(data)).convert('RGB'))
    im = ImageEnhance.Contrast(im).enhance(1.06)
    im = ImageEnhance.Color(im).enhance(0.94)
    w, h = im.size
    tar = 3 / 4
    nw, nh = (int(h * tar), h) if w / h > tar else (w, int(w / tar))
    left, top = (w - nw) // 2, max(0, int((h - nh) * 0.28))
    return im.crop((left, top, left + nw, top + nh)).resize((1200, 1600), Image.LANCZOS)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for out_fn, url in THUMBS.items():
        if (OUT / out_fn).exists() and (OUT / out_fn).stat().st_size > 20000:
            print('skip', out_fn)
            continue
        time.sleep(8)
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
            raw = r.read()
        to_card(raw).save(OUT / out_fn, 'WEBP', quality=85, method=6)
        print('OK', out_fn, len(raw))


if __name__ == '__main__':
    main()