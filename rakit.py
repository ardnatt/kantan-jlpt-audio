"""Di GitHub Actions: menyusun rilis/n1..n5.zip dari paket lama (lama/), rekaman di R2 dan sisa/, lalu mencocokkan sha256."""
import gzip, hashlib, json, os, time, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor

ASAL = os.environ.get('ASAL', 'https://audio.kantanjlpt.com')
sha1 = lambda d: hashlib.sha1(d).hexdigest()
data = {n: open(f'sisa/{n}', 'rb').read() for n in os.listdir('sisa')}
for l in '12345':
    with zipfile.ZipFile(f'lama/n{l}.zip') as z:
        for i in z.infolist():
            if i.filename.endswith('.mp3'):
                d = z.read(i)
                data[sha1(d)] = d
print(len(data), 'rekaman dari paket lama dan sisa')
r2 = dict(b.rstrip('\n').split('\t') for b in gzip.open('stream.tsv.gz', 'rt'))
resep = {l: gzip.open(f'n{l}.resep.gz', 'rt').read().split('\n') for l in '12345'}
perlu = {r[1:] for rs in resep.values() for r in rs if r[0] == 'F'} - data.keys()


def ambil(h):
    url = f"{ASAL}/{r2[h].removeprefix('stream/')}"
    for coba in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'kantan-pack-release'}), timeout=60) as r:
                d = r.read()
            assert sha1(d) == h, f'{url} tidak cocok'
            return h, d
        except Exception:
            if coba == 4:
                raise
            time.sleep(2 ** coba)


with ThreadPoolExecutor(32) as e:
    data.update(e.map(ambil, perlu))
print(len(perlu), 'rekaman dari R2')
os.makedirs('rilis', exist_ok=True)
manifest = json.load(open('manifest.json'))
for l, rs in resep.items():
    with gzip.open(f'n{l}.sisa.gz') as sisa, open(f'rilis/n{l}.zip', 'wb') as o:
        for r in rs:
            o.write(sisa.read(int(r[1:])) if r[0] == 'L' else data[r[1:]])
    cocok = hashlib.sha256(open(f'rilis/n{l}.zip', 'rb').read()).hexdigest() == manifest['levels'][l]['sha256']
    assert cocok, f'n{l}.zip tidak cocok'
    print(f'n{l}.zip cocok')
os.link('manifest.json', 'rilis/manifest.json')
