import os

src_ttc = "/Applications/Microsoft Word.app/Contents/Resources/DFonts/Cambria.ttc"
src_ttf = "/Applications/Microsoft Word.app/Contents/Resources/DFonts/Cambriab.ttf"

dest_dir = "/Users/choclate/.gemini/antigravity-ide/scratch"
os.makedirs(dest_dir, exist_ok=True)

try:
    with open(src_ttc, "rb") as sf, open(os.path.join(dest_dir, "Cambria.ttc"), "wb") as df:
        df.write(sf.read())
    print("Copied Cambria.ttc successfully!")
except Exception as e:
    print("Failed to copy Cambria.ttc:", e)

try:
    with open(src_ttf, "rb") as sf, open(os.path.join(dest_dir, "Cambriab.ttf"), "wb") as df:
        df.write(sf.read())
    print("Copied Cambriab.ttf successfully!")
except Exception as e:
    print("Failed to copy Cambriab.ttf:", e)
