# Face recognition models

These CPU models are from the OpenCV Zoo:

- `face_detection_yunet_2023mar.onnx` — YuNet face detector, MIT License (`LICENSE-YUNET.txt`).
- `face_recognition_sface_2021dec.onnx` — SFace face recognizer, Apache License 2.0 (`LICENSE-SFACE.txt`).

SHA-256:

- YuNet: `8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4`
- SFace: `0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79`

Attendance uses a cosine-similarity threshold of 0.363 as an initial operating point. Validate and tune it with consented data from the intended cameras and environment; staff must review and confirm the draft attendance results.
