# contact sheet: python3 tools/sheet.py <dir> <out.jpg> [cols]
import sys, glob, cv2, numpy as np, os
fs = sorted(glob.glob(sys.argv[1] + '/t*.jpg'), key=lambda f: float(os.path.basename(f)[1:-4]))
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 6
ims = []
for f in fs:
    im = cv2.imread(f); im = cv2.resize(im, (240, 427))
    cv2.putText(im, os.path.basename(f)[1:-4], (6, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
    ims.append(im)
while len(ims) % cols: ims.append(np.zeros_like(ims[0]))
rows = [np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)]
cv2.imwrite(sys.argv[2], np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 85])
