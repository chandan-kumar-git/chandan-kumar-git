"""Gets the open-licence fonts the pictures use from Google Fonts into fonts/. usage: python fonts.py"""
import os, urllib.request
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
HERE = os.path.dirname(os.path.abspath(__file__)) + '/fonts/'; B = 'https://raw.githubusercontent.com/google/fonts/main/ofl/'; os.makedirs(HERE, exist_ok=True)
def get(url, name):
    if not os.path.exists(HERE + name): open(HERE + name, 'wb').write(urllib.request.urlopen(B + url, timeout=60).read())
get('specialgothicexpandedone/SpecialGothicExpandedOne-Regular.ttf', 'SpecialGothicExpandedOne.ttf')
get('specialgothiccondensedone/SpecialGothicCondensedOne-Regular.ttf', 'SpecialGothicCondensedOne.ttf')
get('shrikhand/Shrikhand-Regular.ttf', 'Shrikhand-Regular.ttf')
if not all(os.path.exists(HERE + f'SpecialGothic-{n}.ttf') for n in ('Medium', 'Bold')):
    get('specialgothic/SpecialGothic%5Bwdth,wght%5D.ttf', 'variable.ttf')
    for n, w in (('Medium', 500), ('Bold', 700)): instantiateVariableFont(TTFont(HERE + 'variable.ttf'), {'wght': w, 'wdth': 100}).save(HERE + f'SpecialGothic-{n}.ttf')
    os.remove(HERE + 'variable.ttf')
