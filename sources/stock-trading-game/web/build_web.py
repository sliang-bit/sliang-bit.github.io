"""Pack the web version of the game.

    python build_web.py OUTPUT_FOLDER      (needs Pillow)

Writes game.zip: the game's own files, the images it uses, the fonts, the simulated
prices and web_main.py. Run it again after changing the game.
"""
import io
import os
import sys
import zipfile

from PIL import Image

HERE=os.path.dirname(os.path.abspath(__file__))
GAME=os.path.join(HERE,'..','Final_pygame')
CODE=['ai_strategies.py','drawing.py','game_rules.py','indicators.py','src.py']
NOT_USED={'background.jpg'}
LARGEST=1540     # the width of the game's page

def smaller(path):
    """The same image at the size the game needs, in a smaller file."""
    image=Image.open(path)
    if image.width>LARGEST:
        image=image.resize((LARGEST,round(image.height*LARGEST/image.width)),Image.LANCZOS)
    data=io.BytesIO()
    opaque=image.convert('RGBA').getchannel('A').getextrema()[0]==255
    # pygame looks at the contents of a file, so a photo named .png can hold a JPEG
    if path.endswith('.jpg') or (opaque and os.path.getsize(path)>300000):
        image.convert('RGB').save(data,'JPEG',quality=85)
    else:
        image.convert('RGBA').quantize(256,method=Image.Quantize.FASTOCTREE).save(data,'PNG',optimize=True)
    return min(data.getvalue(),open(path,'rb').read(),key=len)

def build(folder):
    with zipfile.ZipFile(os.path.join(folder,'game.zip'),'w',zipfile.ZIP_DEFLATED) as pack:
        for name in CODE:
            pack.write(os.path.join(GAME,name),name)
        for name in ('web_main.py','prices.json'):
            pack.write(os.path.join(HERE,name),name)
        for name in sorted(os.listdir(os.path.join(HERE,'fonts'))):
            pack.write(os.path.join(HERE,'fonts',name),f'fonts/{name}')
        for name in sorted(os.listdir(os.path.join(GAME,'materials'))):
            if name.endswith(('.png','.jpg')) and name not in NOT_USED:
                pack.writestr(f'materials/{name}',smaller(os.path.join(GAME,'materials',name)))

if __name__=='__main__':
    build(sys.argv[1])
