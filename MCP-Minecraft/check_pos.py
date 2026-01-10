from mcpi.minecraft import Minecraft
import time

mc = Minecraft.create(address="localhost", port=4711)

print("===== 📍 파이썬 좌표 측정기 가동 =====")
print("마인크래프트 게임 안에서 움직여보세요.")
print("울타리 바로 위나 앞에 서서 숫자를 확인하세요.")

try:
    while True:
        p = mc.player.getTilePos()
        
        pos_msg = f"Python Coord -> X:{p.x}, Y:{p.y}, Z:{p.z}"
        mc.postToChat(pos_msg)
        print(pos_msg)
        
        time.sleep(1)
except KeyboardInterrupt:
    print("\n측정을 종료합니다.")