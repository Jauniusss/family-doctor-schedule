from collections import deque
from pyllist import dllist
import json, os, re, sys
from datetime import datetime, date, timedelta

DALYS = [("7:00", "9:00"), ("9:00", "11:00"), ("12:00", "14:00"), ("14:00", "16:00")]
regex_vardas = re.compile(r"^[A-Za-zĄČĘĖĮŠŲŪŽąčęėįšųūž\s-]+$")
regex_asmensKodas = re.compile(r"^[1-6]\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])\d{4}$")

class Pacientas:
    def __init__(self, vardas, pavarde, ak, istorija=None):
        self.vardas = vardas
        self.pavarde = pavarde
        self.ak = ak
        self.istorija = deque(istorija or [])

    def prideti_istorija(self, diag, simpt, laikas):
        self.istorija.append({
            "data": str(date.today()),
            "laikas": laikas,
            "simptomai": simpt,
            "diagnoze": diag
        })

    def grazinti(self):
        return {"vardas": self.vardas, "pavarde": self.pavarde, "asmens_kodas": self.ak, "istorija": list(self.istorija)}

class Lapelis:
    def __init__(self, laikas, tipas="standartinis", pac=None, simptomai=""):
        self.laikas = laikas
        self.tipas = tipas
        self.pacientas = pac
        self.simptomai = simptomai
        self.diagnoze = None

    def grazinti(self):
        return {
            "laikas": self.laikas,
            "tipas": self.tipas,
            "pacientas": self.pacientas.grazinti() if self.pacientas else None,
            "simptomai": self.simptomai,
            "diagnoze": self.diagnoze
        }

def sukurti_tarpus(prad, paba):
    formatas = "%H:%M"
    start = datetime.strptime(prad, formatas)
    end = datetime.strptime(paba, formatas)
    esamas = start
    tarpai = []
    while esamas < end:
        kitas = esamas + timedelta(minutes=15)
        tarpai.append(f"{esamas.strftime(formatas)}-{kitas.strftime(formatas)}")
        esamas = kitas
    return tarpai

def validuoti(vardas, pavarde, ak):
    if not regex_vardas.match(vardas):
        return False, "Vardas netinkamas"
    if not regex_vardas.match(pavarde):
        return False, "Pavardė netinkama"
    if not regex_asmensKodas.match(ak):
        return False, "Asmens kodas netinkamas"
    return True, ""

def ikelti_pacienta(ak):
    p = f"Pacientas-{ak}.json"
    if not os.path.exists(p):
        raise FileNotFoundError(f"Nerastas {p}")
    d = json.load(open(p, encoding="utf-8"))
    return Pacientas(d["vardas"], d["pavarde"], d["asmens_kodas"], d.get("istorija", []))

def issaugoti_pacienta(pac):
    json.dump(pac.grazinti(), open(f"Pacientas-{pac.ak}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def issaugoti_aptarnauta(lap):
    pav = f"Istorija-{date.today()}.json"
    data = []
    if os.path.exists(pav):
        data = json.load(open(pav, encoding="utf-8"))
    data.append(lap.grazinti())
    json.dump(data, open(pav, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def sukurti_tvarkarasti():
    failas = f"Tvarkarastis-{date.today()}.json"
    if not os.path.exists(failas):
        raise FileNotFoundError(f"{failas} failas nerastas")
    duomenys = json.load(open(failas, encoding="utf-8"))
    diena = dllist()
    for prad, paba in DALYS:
        dalis = deque()
        for t in sukurti_tarpus(prad, paba):
            if t in duomenys:
                ak = str(duomenys[t])
                pac = ikelti_pacienta(ak)
                lap = Lapelis(t, "standartinis", pac)
            else:
                lap = Lapelis(t)
            dalis.append(lap)
        diena.append(dalis)
    return diena

def spausdinti_tvarkarasti(tv):
    print("\nDIENOS TVARKARAŠTIS")
    print("--------------------------------")
    for i, dalis in enumerate(tv, start=1):
        print(f"\n--- {i} dalis ---")
        for lap in dalis:
            tipas = {"standartinis": "–", "papildomas": "+++", "skubu": "!!!"}[lap.tipas]
            pac = lap.pacientas
            if pac:
                print(f"{tipas} {lap.laikas}: {pac.vardas} {pac.pavarde} ({pac.ak})")
            else:
                print(f"{tipas} {lap.laikas}: laisvas")
    print("--------------------------------\n")

def gauti_artimiausia(tv):
    for dalis in tv:
        while dalis and not dalis[0].pacientas:
            dalis.popleft()
        if dalis and dalis[0].pacientas:
            return dalis[0], dalis
    return None, None

def artimiausias(tv):
    lap, _ = gauti_artimiausia(tv)
    if lap and lap.pacientas:
        pac = lap.pacientas
        print(f"Artimiausias pacientas: {pac.vardas} {pac.pavarde} ({pac.ak}) {lap.laikas}")
    else:
        print("Artimiausių pacientų nėra.")

def prideti_papildoma(tv):
    dalis_skirta = None
    _, aktyvi_dalis = gauti_artimiausia(tv)
    if not aktyvi_dalis:
        print("Nebegalima daugiau pridėti.")
        return

    dabartinis_mazgas = tv.first
    while dabartinis_mazgas and dabartinis_mazgas.value is not aktyvi_dalis:
        dabartinis_mazgas = dabartinis_mazgas.next

    while dabartinis_mazgas:
        dalis = dabartinis_mazgas.value
        
        neplanuoti = sum(1 for l in dalis if l.pacientas and l.tipas in ["papildomas", "skubu"])
        
        if neplanuoti < 2:
            dalis_skirta = dalis
            break
        
        dabartinis_mazgas = dabartinis_mazgas.next

    if not dalis_skirta:
        print("Visose dalyse jau yra 2 neplanuoti pacientai. Papildomo paciento pridėti negalima.")
        return
    
    while True:
        vard = input("Vardas: ").strip()
        pav = input("Pavardė: ").strip()
        ak = input("Asmens kodas: ").strip()

        ok, msg = validuoti(vard, pav, ak)
        if ok:
            break
        print(f"Klaida: {msg}")

    simpt = ""
    while not simpt:
        simpt = input("Įveskite paciento simptomus: ").strip()
        if not simpt:
            print("Simptomai privalomi")

    if os.path.exists(f"Pacientas-{ak}.json"):
        pac = ikelti_pacienta(ak)
    else:
        pac = Pacientas(vard, pav, ak)
        issaugoti_pacienta(pac)

    dalis_skirta.append(Lapelis("papildomas", "papildomas", pac, simpt))
    print("+++ Papildomas pacientas pridėtas į dalį")




def prideti_skubu(tv):
    _, aktyvi_dalis = gauti_artimiausia(tv)
    if not aktyvi_dalis:
        print("Nebegalima daugiau pridėti.")
        return

    neplanuoti = sum(1 for l in aktyvi_dalis if l.tipas in ["papildomas", "skubu"])
    if neplanuoti >= 2:
        print("Daugiau skubių pacientų pridėti negalima.")
        return

    while True:
        vard = input("Vardas: ").strip()
        pav = input("Pavardė: ").strip()
        ak = input("Asmens kodas: ").strip()
        
        ok, msg = validuoti(vard, pav, ak)
        if ok:
            break
        print(f"Klaida: {msg}")

    simpt = ""
    while not simpt:
        simpt = input("Įveskite paciento simptomus: ").strip()
        if not simpt:
            print("Simptomai privalomi")

    if os.path.exists(f"Pacientas-{ak}.json"):
        pac = ikelti_pacienta(ak)
    else:
        pac = Pacientas(vard, pav, ak)
        issaugoti_pacienta(pac)

    aktyvi_dalis.appendleft(Lapelis("skubu", "skubu", pac, simpt))
    print("!!! Skubus pacientas pridėtas")

def priimti_pacienta(tv):
    for dalis in tv:
        while dalis and not dalis[0].pacientas:
            dalis.popleft()

        if not dalis:
            continue

        lap = dalis.popleft()
        pac = lap.pacientas

        print(f"Aptarnaujamas pacientas: {pac.vardas} {pac.pavarde} ({pac.ak}) {lap.laikas}")

        if pac.istorija:
            print("\n--- Paciento istorija ---")
            for l in pac.istorija:
                print(f"{l['data']} {l['laikas']}: {l['diagnoze']}     Simptomai: {l['simptomai']}")
            print("--------------------------")

        if lap.simptomai:
            print(f"Anksčiau pateikti simptomai: {lap.simptomai}")
            keisti = input("Ar norite atnaujinti simptomus? (taip/ne): ").strip().lower()
            if keisti == "taip":
                nauji = ""
                while not nauji:
                    nauji = input("Įveskite naujus simptomus: ").strip()
                    if not nauji:
                        print("Simptomai privalomi")
                lap.simptomai = nauji
        else:
            simpt = ""
            while not simpt:
                simpt = input("Įveskite paciento simptomus: ").strip()
                if not simpt:
                    print("Simptomai privalomi")
            lap.simptomai = simpt

        diag = ""
        while not diag:
            diag = input("Įveskite diagnozę: ").strip()
            if not diag:
                print("Diagnozė privaloma")

        lap.diagnoze = diag
        pac.prideti_istorija(diag, lap.simptomai, lap.laikas)
        issaugoti_pacienta(pac)
        issaugoti_aptarnauta(lap)
        print(f"{pac.vardas} {pac.pavarde} aptarnautas ir ištrintas iš eilės\n")
        return

    print("Pacientų nėra. Visi aptarnauti arba grafikas tuščias.")

def main():
    try:
        tvark = sukurti_tvarkarasti()
    except FileNotFoundError as e:
        print(e)
        sys.exit(1)

    while True:
        artimiausias(tvark)
        print("1. Rodyti tvarkaraštį\n2. Pridėti neplanuotą\n3. Pridėti skubų\n4. Priimti pacientą\n5. Išeiti")
        ived = input("Pasirinkimas: ")
        if ived == "1":
            spausdinti_tvarkarasti(tvark)
        elif ived == "2":
            prideti_papildoma(tvark)
        elif ived == "3":
            prideti_skubu(tvark)
        elif ived == "4":
            priimti_pacienta(tvark)
        elif ived == "5":
            print("Programa sustojo.")
            break
        else:
            print("Tokio pasirinkimo nėra.")

if __name__ == "__main__":
    main()