import sys
from PIL import Image
from pytesseract import Output
import pytesseract

if len(sys.argv) < 2:
    raise SystemExit('Use: python dump_ocr_file.py <imagem>')

im = Image.open(sys.argv[1])
data = pytesseract.image_to_data(im, lang='por+eng', output_type=Output.DICT)
for i, text in enumerate(data['text']):
    text = text.strip()
    if not text:
        continue
    left = data['left'][i]
    top = data['top'][i]
    line = data.get('line_num', [0]*len(data['text']))[i]
    conf = data['conf'][i]
    print(f"{i}: {text!r} left={left} top={top} line={line} conf={conf}")
