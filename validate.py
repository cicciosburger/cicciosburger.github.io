import json, os, sys, subprocess

MENU_FILE = 'menu.json'
ALLERGENI_FILE = 'allergeni.json'
DATA_FILE = 'data.json'
EVENT_FILE = 'foodtruck-evento.json'


def load_json(path):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        print(f"  [ERROR] {path} ha un errore di sintassi alla riga {e.lineno}, colonna {e.colno}: {e.msg}")
    except FileNotFoundError:
        print(f"  [ERROR] File mancante: {path}")
    return None


def run_eslint():
    """Controllo statico dei nomi non definiti (no-undef) via ESLint."""
    files = [f for f in ('script.js', 'translations.js') if os.path.exists(f)]
    if not files:
        return False
    cmd = 'npx --yes eslint@9 ' + ' '.join(files)
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=False, shell=True)
    except FileNotFoundError:
        print("  [WARNING] npx non trovato nel PATH, salto il controllo no-undef")
        return False
    output = (res.stdout or '').strip() or (res.stderr or '').strip()
    if res.returncode != 0:
        print("  [ERROR] Nomi non definiti (ESLint no-undef):")
        for line in output.split('\n'):
            print(f"    {line}")
        return True
    print("  [OK] nessun nome non definito.")
    return False


def split_ingredients(text):
    """Divide gli ingredienti sulle virgole senza spezzare quelle tra parentesi."""
    parts = []
    current = ''
    depth = 0
    for ch in str(text):
        if ch == '(':
            depth += 1
        elif ch == ')':
            depth = max(0, depth - 1)
        if ch == ',' and depth == 0:
            if current.strip():
                parts.append(current.strip())
            current = ''
        else:
            current += ch
    if current.strip():
        parts.append(current.strip())
    return parts


def check_menu(menu, source, allergeni):
    """Controlla immagini, campi obbligatori e allergeni di un menu."""
    error = False

    for category, items in menu.items():
        for i, item in enumerate(items):
            title = item.get('title', f'Prodotto #{i} in {category}')

            if 'title' not in item or not str(item['title']).strip():
                print(f"  [ERROR] Manca il 'title' nel prodotto #{i} in {category}")
                error = True
            if 'price' not in item or str(item['price']).strip() == '':
                print(f"  [ERROR] Manca il 'price' in: {title}")
                error = True
            if 'available_in' not in item or not isinstance(item['available_in'], list):
                print(f"  [ERROR] Manca array 'available_in' in: {title}")
                error = True

            if item.get('thumb'):
                path = item['thumb'].lstrip('./')
                if not os.path.exists(path):
                    print(f"  [ERROR] Immagine mancante in {source}: {path} (Prodotto: {title})")
                    error = True

            ingredients = item.get('ingredients')
            # Ignoriamo i menù combo
            if ingredients and '+' not in ingredients:
                for ing in split_ingredients(ingredients):
                    name = ing.split(':')[0].strip()
                    if name and name not in allergeni:
                        print(f"  [ERROR] Manca allergene per: '{name}' (nel prodotto '{title}')")
                        error = True

    return error


def validate():
    error = False

    print("1. Controllo Sintassi JSON...")
    parsed = {}
    for file in [MENU_FILE, ALLERGENI_FILE, DATA_FILE, EVENT_FILE]:
        parsed[file] = load_json(file)
        if parsed[file] is None:
            error = True
        else:
            print(f"  [OK] {file} sintassi valida.")

    if error:
        return False

    menu = parsed[MENU_FILE]
    allergeni = parsed[ALLERGENI_FILE]
    data = parsed[DATA_FILE]
    event = parsed[EVENT_FILE]

    print("\n2. Controllo menu.json (immagini, schema, allergeni)...")
    if check_menu(menu, MENU_FILE, allergeni):
        error = True

    print("\n3. Controllo Immagini data.json...")
    for name, item in data.items():
        if 'image' in item and item['image']:
            path = item['image'].lstrip('./')
            if not os.path.exists(path):
                print(f"  [ERROR] Immagine mancante in data.json: {path} (Prodotto: {name})")
                error = True

    print("\n4. Controllo menu evento foodtruck...")
    if check_menu(event.get('menu', {}), EVENT_FILE, allergeni):
        error = True
    if event.get('active') and not event.get('menu'):
        print(f"  [ERROR] {EVENT_FILE} è attivo ma non contiene 'menu'")
        error = True

    print("\n5. Controllo Sintassi JavaScript...")
    for js_file in ['script.js', 'translations.js']:
        if os.path.exists(js_file):
            try:
                res = subprocess.run(['node', '-c', js_file], capture_output=True, text=True, check=False)
                if res.returncode != 0:
                    print(f"  [ERROR] Errore di sintassi in {js_file}:")
                    for line in res.stderr.strip().split('\n'):
                        print(f"    {line}")
                    error = True
                else:
                    print(f"  [OK] {js_file} sintassi valida.")
            except FileNotFoundError:
                print(f"  [WARNING] Node.js non trovato nel PATH, impossibile eseguire il lint di {js_file}")

    print("\n6. Controllo nomi non definiti (ESLint no-undef)...")
    if run_eslint():
        error = True

    if error:
        print("\n[FALLITO] ALCUNI TEST SONO FALLITI. Controlla gli errori sopra.")
        return False
    else:
        print("\n[SUCCESSO] TUTTI I TEST PASSATI! Pronto per il push.")
        return True


if __name__ == '__main__':
    if not validate():
        sys.exit(1)
