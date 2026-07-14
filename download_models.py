import numpy as np
from PIL import Image
from rapidocr import RapidOCR

print('Verifying RapidOCR engine (PP-OCRv6 models are bundled in the package)...')

engine = RapidOCR()
img = Image.new('RGB', (100, 30), 'white')
result = engine(np.array(img))

model_dir = __import__('rapidocr').__file__
print(f'\nRapidOCR is ready!')
print(f'  Package location: {model_dir}')
print(f'  Models bundled at: {__import__("pathlib").Path(model_dir).parent / "rapidocr" / "models"}')
print(f'  Result format: {len(result.txts) if result.txts else 0} text blocks detected')
