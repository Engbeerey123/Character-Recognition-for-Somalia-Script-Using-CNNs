import cv2
import numpy as np

# Somali characters list (update as per your model classes)
somali_chars = ['A', 'B', 'C', 'D', 'DH', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'KH', 'L', 'M', 'N', 'O', 'Q', 'R', 'S', 'SH', 'T', 'U', 'W', 'X',
                'Y', 'a', 'b', 'c', 'd', 'dh', 'e', 'f', 'g', 'h', 'i', 'j', 'k', 'kh', 'l', 'm', 'n', 'o', 'q', 'r', 's', 'sh', 't', 'u', 'w', 'x', 'y']


def preprocess_image(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    gray = cv2.resize(gray, (64, 64))
    gray = gray / 255.0
    return np.expand_dims(gray, axis=(0, -1))


def predict_characters(img, model):
    preprocessed = preprocess_image(img)
    prediction = model.predict(preprocessed)
    char_index = np.argmax(prediction)
    return somali_chars[char_index]
