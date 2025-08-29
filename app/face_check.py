import face_recognition
from PIL import Image
import numpy as np
import os

def load_image_as_rgb(image_path):
    try:
        if not os.path.exists(image_path) or os.path.getsize(image_path) == 0:
            raise ValueError("Image file does not exist or is empty.")
        image = Image.open(image_path).convert("RGB")
        arr = np.array(image)
        if arr.dtype != np.uint8:
            arr = arr.astype(np.uint8)
        if arr.ndim != 3 or arr.shape[2] != 3:
            raise ValueError("Image is not a valid RGB image.")
        return arr
    except Exception as e:
        raise ValueError(f"Error loading image: {e}")

def compare_faces(image1_path, image2_path):
    try:
        image1_rgb = load_image_as_rgb(image1_path)
        image2_rgb = load_image_as_rgb(image2_path)

        enc1 = face_recognition.face_encodings(image1_rgb)
        enc2 = face_recognition.face_encodings(image2_rgb)

        if not enc1 or not enc2:
            return {"match": False, "message": "No face detected in one or both images."}

        match = face_recognition.compare_faces([enc1[0]], enc2[0])[0]
        distance = face_recognition.face_distance([enc1[0]], enc2[0])[0]

        return {
            "match": bool(match),
            "distance": round(float(distance), 3),
            "message": "Faces matched successfully" if match else "Faces do not match"
        }

    except Exception as e:
        return {"match": False, "message": f"Error: {str(e)}"}