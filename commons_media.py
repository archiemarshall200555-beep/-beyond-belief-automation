import urllib.request, urllib.parse, json, io, pathlib
from PIL import Image
UA="BeyondBeliefDocumentaryPreview/1.0 (GitHub educational media prototype)"
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":UA}),timeout=20) as r:
        return r.read(15000000)
photos=None
def get_photo(i):
    global photos
    if photos is None:
        photos=[]
        try:
            q={"action":"query","format":"json","generator":"search","gsrsearch":"Tristan da Cunha filetype:bitmap","gsrnamespace":6,"gsrlimit":30,"prop":"imageinfo","iiprop":"url|extmetadata","iiurlwidth":1200}
            data=json.loads(fetch("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(q)))
            for p in data.get("query",{}).get("pages",{}).values():
                a=p.get("imageinfo",[{}])[0]; m=a.get("extmetadata",{})
                license=m.get("LicenseShortName",{}).get("value","")
                if license not in ("Public domain","CC0","CC0 1.0"): continue
                if m.get("Restrictions",{}).get("value","").strip(): continue
                photos.append((a.get("thumburl",a.get("url")),a.get("descriptionurl"),license))
        except Exception as e: print("Commons unavailable:",e)
    if i>=len(photos): return None
    try:
        url,source,license=photos[i]
        im=Image.open(io.BytesIO(fetch(url))).convert("RGB")
        with pathlib.Path("output/image-credits.txt").open("a") as f: f.write(f"Scene {i+1}: {source} | {license}\n")
        return im
    except Exception as e:
        print("Image unavailable:",e)
        return None
