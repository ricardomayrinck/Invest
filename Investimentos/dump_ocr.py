from pytesseract import Output
from PIL import Image

im = Image.open('XP1.jfif')
data = __import__('pytesseract').image_to_data(im, lang='por+eng', output_type=Output.DICT)
for i, text in enumerate(data['text']):
    text = text.strip()
    if not text:
        continue
    left = data['left'][i]
    top = data['top'][i]
    conf = data['conf'][i]
    line = data.get('line_num', [0] * len(data['text']))[i]
    print(f"{i}: {text!r} left={left} top={top} line={line} conf={conf}")
