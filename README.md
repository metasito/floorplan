# Unit 13 – pianta, render e configuratore

Pianta dell'appartamento, render fotorealistici in Blender Cycles, un configuratore 3D nel browser
e i siti di confronto degli schemi (foto + tour 360°).

## Avvio rapido

### 1. Guardare i render (nessun requisito oltre Python)

```sh
cd renders/out_schemes/site && python3 -m http.server 8020
```

Apri **http://localhost:8020**: 4 schemi (Caldo, Nordico, Terracotta, Calce e grafite) stanza per
stanza, confronto affiancato, tour 360°, e nei bagni il selettore **Mosaico 10×10 / Gres 60×120**.

Il sito dello schema originale: `cd renders/out_warm/site && python3 -m http.server 8021`.

Le pagine vanno aperte da un server: aperte con doppio clic (`file://`) le immagini e il tour non si caricano.

### 2. Configuratore 3D (cambiare pavimenti, colori, mobili, posizioni)

Doppio clic su `configurator/start.command`, oppure:

```sh
python3 -m venv .venv && .venv/bin/pip install pillow numpy ezdxf   # solo la prima volta
.venv/bin/python configurator/server.py
```

Apri **http://localhost:8013**. Si spostano e ruotano i mobili, si cambiano finiture, colori e
formato delle piastrelle. I layout salvati finiscono in `configurator/layouts/`.
Il pulsante render chiede l'immagine a Blender (serve il punto 3); i risultati vanno in `configurator/renders/`.

### 3. Fare i render (serve Blender)

Requisiti: **Blender 5.2** in `/Applications/Blender.app` (macOS, GPU Metal) e la `.venv` del punto 2.

Anteprima veloce di una stanza (circa 1 minuto):

```sh
cd renders
/Applications/Blender.app/Contents/MacOS/Blender -b --factory-startup --disable-autoexec \
  --python shoot.py -- --config "../configurator/layouts/Nordico chiaro.json" \
  --views bath1 --samples 96 --noise 0.03 --res 1200 800 --out /tmp/preview
```

- `--config`: qualsiasi layout in `configurator/layouts/`, anche uno salvato dal configuratore
- `--views`: `living_day living_dusk kitchen_day hall bedroom1 bedroom2 bath1 bath2 balcony_a balcony_b cutaway topplan`
  e i panorami `pano_living pano_dining pano_hall pano_bedroom1 pano_bedroom2 pano_bath1 pano_bath2 pano_balcony`
- qualità finale: `--samples 768 --noise 0.008 --res 2400 1600` (circa 11 min a foto su M1 Max);
  panorami: `--pano-samples 512 --noise 0.012 --pano-res 4096 2048` (circa 16 min)

Tutti gli schemi, foto e 360°, in una volta (ci vogliono molte ore, quindi lascialo girare di notte):

```sh
cd renders
nohup caffeinate -i ./render_schemes.sh > out_schemes/nohup.log 2>&1 &
tail -f out_schemes/render.log          # avanzamento
```

Lo script salta le immagini già fatte: se lo fermi e lo rilanci, riparte da dove era arrivato.
Se una vista resta bloccata più di 40 minuti la chiude e la rifà.
`./render_schemes.sh nordic` rifà solo uno schema.

Dopo il render, aggiorna il sito:

```sh
cd renders && ../.venv/bin/python make_schemes_site.py
```

## Modificare gli schemi

- `renders/schemes.py`: gli schemi alternativi (finiture, mobili, isola cucina, gres grande).
  `python3 schemes.py` riscrive i layout in `configurator/layouts/`.
- `renders/catalog.py`: catalogo di mobili e finiture. Dopo una modifica:
  `python3 catalog.py ../configurator/assets/catalog.json`
- Mobili nuovi per il configuratore web: `Blender -b --python export_web.py -- ../configurator/assets <kind ...>`
- `renders/configured.py`: costruisce la scena Blender da un layout; `renders/design.py`: materiali.

## Cartelle

| Cartella | Contenuto |
|---|---|
| `renders/out_schemes/<schema>/` | foto e panorami finiti (JPG) dei 3 schemi nuovi |
| `renders/out_schemes/<schema>_large/` | i bagni con gres 60×120 |
| `renders/out_schemes/site/` | sito di confronto |
| `renders/out_warm/` | schema originale e il suo sito |
| `configurator/` | editor 3D nel browser e server di render |
| `unit13_floorplan.*` | pianta (PDF, DXF, PNG) |

I PNG grezzi a 16 bit dei render nuovi (`out_schemes/*/raw/`, circa 2 GB) non sono nel repository:
si rigenerano con `render_schemes.sh`.
