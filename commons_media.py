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
            q={"action":"query","format":"json","titles":"File:TristanDaCunha.jpg|File:Tristan_Da_Cunha_(249833017).jpeg|File:Tristan_da_Cunha_ASTER.jpg|File:Tristan_da_Cunha_Island_(ASTER).jpg|File:Flag-map_of_Tristan_Da_Cunha_(all).png","prop":"imageinfo","iiprop":"url|extmetadata","iiurlwidth":1200}
            data=json.loads(fetch("https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(q)))
            print("Commons response pages:",len(data.get("query",{}).get("pages",{})), "error:",data.get("error"))
            for p in data.get("query",{}).get("pages",{}).values():
                a=p.get("imageinfo",[{}])[0]; m=a.get("extmetadata",{})
                license=m.get("LicenseShortName",{}).get("value","")
                if license not in ("Public domain","CC0","CC0 1.0"): continue
                if m.get("Restrictions",{}).get("value","").strip(): continue
                photos.append((a.get("thumburl",a.get("url")),a.get("descriptionurl"),license))
        except Exception as e: print("Commons unavailable:",e)
    if not photos: return None
    i=i%len(photos)
    try:
        url,source,license=photos[i]
        im=Image.open(io.BytesIO(fetch(url))).convert("RGB")
        with pathlib.Path("output/image-credits.txt").open("a") as f: f.write(f"Scene {i+1}: {source} | {license}\n")
        return im
    except Exception as e:
        print("Image unavailable:",e)
        return None
