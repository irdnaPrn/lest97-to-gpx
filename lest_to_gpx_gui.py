import sys
import datetime
from tkinter import Tk, filedialog
from pyproj import Transformer


# --- Funktsioonid (need EI ole try sees) --- #

def parse_datetime(line):
    # Ootab: DD.MM.YY HH:MM
    try:
        return datetime.datetime.strptime(line.strip(), "%d.%m.%y %H:%M")
    except ValueError:
        return None


def parse_point(line, line_no):
    # Ootab: <nr> <X> <Y> [Z]
    if ',' in line:
        parts = line.strip().split(',')
    else:
        parts = line.strip().split()

    if len(parts) < 3:
        return None

    name = parts[0]
    try:
        x = float(parts[1])
        y = float(parts[2])
        z = float(parts[3]) if len(parts) > 3 else None
    except ValueError:
        sys.stderr.write(f"Vigane rida {line_no}: {line.strip()}\n")
        return None

    return {'name': name, 'x': x, 'y': y, 'z': z}


def isoformat_utc(dt):
    return dt.replace(microsecond=0).isoformat() + "Z"


def choose_file():
    # Tkinter dialoogiaken faili valimiseks
    root = Tk()
    root.withdraw()  # Peidab põhikuva
    file_path = filedialog.askopenfilename(
        title="Vali sisendfail",
        filetypes=[("Text Files", "*.txt *.csv")]
    )
    return file_path


def convert_to_gpx(input_file, interval=4):
    output_file = input_file.rsplit(".", 1)[0] + ".gpx"

    try:
        with open(input_file, encoding="utf-8-sig") as f:
            lines = f.readlines()
    except FileNotFoundError:
        print(f"Faili {input_file} ei leitud.")
        return

    # Esimene mitte-tühi rida peaks sisaldama kuupäeva
    ts_line = next((l for l in lines if l.strip()), None)
    base_time = parse_datetime(ts_line)

    if not base_time:
        # Kui kuupäev puudub → kasuta praegust Eesti aega
        base_time = datetime.datetime.now(datetime.UTC) + datetime.timedelta(hours=2)
        print(f"Kuupäeva ei leitud, kasutame praegust aega (Eesti): {base_time.strftime("%d.%m.%y %H:%M")}")

    # Teised read: punktid
    points = []
    for idx, line in enumerate(lines[1:], start=2):
        if not line.strip() or line.strip().startswith("#"):
            continue
        pt = parse_point(line, idx)
        if pt:
            points.append(pt)

    if not points:
        print("Punkte ei leitud.")
        return

    # Koordinaatide teisendus L-EST97 → WGS84
    transformer = Transformer.from_crs("EPSG:3301", "EPSG:4326", always_xy=True)

    # GPX päis ja jalus
    gpx_header = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<gpx version="1.1" creator="l_est97_to_gpx.py" '
        'xmlns="http://www.topografix.com/GPX/1/1" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
        'xsi:schemaLocation="http://www.topografix.com/GPX/1/1 '
        'http://www.topografix.com/GPX/1/1/gpx.xsd">\n'
    )
    gpx_footer = '</gpx>\n'

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(gpx_header)
        f.write("  <trk>\n    <name>L-EST97 trace</name>\n    <trkseg>\n")

        for i, pt in enumerate(points):
            lon, lat = transformer.transform(pt["y"], pt["x"])
            timestamp = isoformat_utc(base_time + datetime.timedelta(seconds=i * interval))

            f.write(f'      <trkpt lat="{lat:.8f}" lon="{lon:.8f}">\n')

            if pt["z"] is not None:
                f.write(f'        <ele>{pt["z"]:.3f}</ele>\n')

            f.write(f'        <time>{timestamp}</time>\n')
            f.write(f'        <name>{pt["name"]}</name>\n')
            f.write('      </trkpt>\n')

        f.write("    </trkseg>\n  </trk>\n")
        f.write(gpx_footer)

    print(f"GPX loodud: {output_file}")


# --- Põhiosa: ainult see on try-except-finally sees --- #

if __name__ == "__main__":
    try:
        # Faili valimine
        input_file = choose_file()

        if input_file:
            convert_to_gpx(input_file)
        else:
            print("Sisendfaili ei valitud.")

    except Exception as e:
        # Kõik ettenägematud vead jäädvustatakse
        print("Viga:")
        print(e)

    finally:
        # Aken jääb lahti, kui skripti käivitada topeltklõpsuga
        input("Vajuta Enter, et väljuda...")
