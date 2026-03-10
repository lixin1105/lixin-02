import cv2
import torch
from config import INSECT_CLASSES, CONFIDENCE_THRESHOLD, CAMERA_WIDTH, CAMERA_HEIGHT

# 加载YOLOv5模型（首次运行会自动下载）
model = torch.hub.load('ultralytics/yolov5', 'yolov5s', pretrained=True)
# 初始化摄像头
cap = cv2.VideoCapture(0)
cap.set(3, CAMERA_WIDTH)
cap.set(4, CAMERA_HEIGHT)

def detect_insect():
    """识别昆虫并返回结果"""
    ret, frame = cap.read()
    if not ret:
        return [], frame
    
    # YOLOv5推理
    results = model(frame)
    detections = []
    
    # 筛选昆虫结果
    for *box, conf, cls in results.xyxy[0]:
        class_name = model.names[int(cls)]
        if class_name in INSECT_CLASSES and conf > CONFIDENCE_THRESHOLD:
            detections.append({
                "class": class_name,
                "confidence": float(conf),
                "bbox": [int(x) for x in box]
            })
    
    # 绘制检测框
    frame = results.render()[0]
    return detections, frame

def release_camera():
    """释放摄像头"""
    cap.release()
    cv2.destroyAllWindows()

# 测试代码
if __name__ == "__main__":
    try:
        while True:
            detections, frame = detect_insect()
            print(f"识别到昆虫: {detections}")
            cv2.imshow("Insect Detection", frame)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
    finally:
        release_camera()