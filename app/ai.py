"""YuNet face detection and SFace embeddings for class-wise attendance matching."""
import os
import cv2
import numpy as np

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "models")
DETECTOR_MODEL = os.path.join(MODEL_DIR, "face_detection_yunet_2023mar.onnx")
RECOGNIZER_MODEL = os.path.join(MODEL_DIR, "face_recognition_sface_2021dec.onnx")

try:
    if not hasattr(cv2, "FaceDetectorYN_create") or not hasattr(cv2, "FaceRecognizerSF_create"):
        raise RuntimeError("OpenCV 4.10 or later is required for YuNet and SFace")
    if not os.path.isfile(DETECTOR_MODEL) or not os.path.isfile(RECOGNIZER_MODEL):
        raise FileNotFoundError("YuNet/SFace model files are missing from backend/models")
    _detector = cv2.FaceDetectorYN_create(DETECTOR_MODEL, "", (320, 320), 0.8, 0.3, 5000)
    _recognizer = cv2.FaceRecognizerSF_create(RECOGNIZER_MODEL, "")
    REAL = True
except Exception as e:
    print("YuNet/SFace unavailable:", e)
    _detector = None
    _recognizer = None
    REAL = False

THRESH = 0.363
EMBEDDING_DIM = 128

def decode(data):
    return cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)

def quality(img):
    if img is None: return ["Image could not be read. Upload a JPG or PNG photo."]
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY); out = []
    if gray.mean() < 70: out.append("Image is too dark. Turn on the lights and retake.")
    if cv2.Laplacian(gray, cv2.CV_64F).var() < 60: out.append("Image is blurry. Hold the phone steady and retake.")
    return out

def _iou(a, b):
    x1, y1, x2, y2 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    intersection = max(0, x2 - x1) * max(0, y2 - y1)
    union = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - intersection
    return intersection / union if union else 0

def _faces(img):
    height, width = img.shape[:2]
    _detector.setInputSize((width, height))
    _, faces = _detector.detect(img)
    return [] if faces is None else faces

def _embedding(img, face):
    aligned = _recognizer.alignCrop(img, face)
    feature = _recognizer.feature(aligned).reshape(-1).astype(np.float32)
    norm = float(np.linalg.norm(feature))
    return (feature / norm).tolist() if norm else None

def detect(img):
    """Detect and embed faces in overlapping tiles to retain small back-row faces."""
    height, width = img.shape[:2]; tile_size, stride = 1280, 1024
    xs = sorted(set(list(range(0, max(width - tile_size, 0), stride)) + [max(width - tile_size, 0)]))
    ys = sorted(set(list(range(0, max(height - tile_size, 0), stride)) + [max(height - tile_size, 0)]))
    found = []
    for y in ys:
        for x in xs:
            tile = img[y:y+tile_size, x:x+tile_size]
            for face in _faces(tile):
                embedding = _embedding(tile, face[:-1])
                if embedding is None: continue
                left, top, face_width, face_height = face[:4]
                box = np.array([left+x, top+y, left+face_width+x, top+face_height+y], dtype=np.float32)
                found.append((float(face[-1]), box, embedding))
    found.sort(key=lambda item: -item[0]); kept = []
    for score, box, embedding in found:
        if all(_iou(box, existing[1]) < 0.4 for existing in kept):
            kept.append((score, box, embedding))
    return [{"bbox": box.tolist(), "width": float(box[2]-box[0]), "emb": embedding}
            for _, box, embedding in kept]

def embed_single(img):
    faces = _faces(img)
    if len(faces) != 1: return None
    return _embedding(img, faces[0][:-1])

def match(faces, roster):
    """Return each detected face's best identity, restricted to the class roster."""
    results = []
    for face in faces:
        best_id, best_similarity = None, -1
        for student_id, embeddings in roster.items():
            compatible = [embedding for embedding in embeddings if len(embedding) == EMBEDDING_DIM]
            similarity = max(float(np.dot(face["emb"], np.asarray(embedding, dtype=np.float32)))
                             for embedding in compatible) if compatible else -1
            if similarity > best_similarity: best_id, best_similarity = student_id, similarity
        matched = best_similarity >= THRESH
        results.append({"student_id": best_id if matched else None,
                        "similarity": round(best_similarity, 3),
                        "confidence": None,
                        "small": face["width"] < 60})
    return results
