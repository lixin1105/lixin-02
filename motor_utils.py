import RPi.GPIO as GPIO
from config import MOTOR_IN1, MOTOR_IN2, RELAY_PIN

# 初始化GPIO
GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)
GPIO.setup([MOTOR_IN1, MOTOR_IN2, RELAY_PIN], GPIO.OUT)
GPIO.output([MOTOR_IN1, MOTOR_IN2, RELAY_PIN], GPIO.LOW)

def motor_on():
    """开启电机（正转通风）"""
    GPIO.output(RELAY_PIN, GPIO.HIGH)
    GPIO.output(MOTOR_IN1, GPIO.HIGH)
    GPIO.output(MOTOR_IN2, GPIO.LOW)
    return {"status": "on"}

def motor_off():
    """关闭电机"""
    GPIO.output([MOTOR_IN1, MOTOR_IN2], GPIO.LOW)
    GPIO.output(RELAY_PIN, GPIO.LOW)
    return {"status": "off"}

def cleanup():
    """清理GPIO"""
    GPIO.cleanup()

# 测试代码
if __name__ == "__main__":
    try:
        motor_on()
        import time
        time.sleep(5)
        motor_off()
    finally:
        cleanup()