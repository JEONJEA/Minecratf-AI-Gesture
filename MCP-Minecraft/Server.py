import asyncio
import os
import sys
from mcpi.minecraft import Minecraft
from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv

load_dotenv()
MC_HOST = os.getenv("MC_HOST", "localhost")
MC_PORT = int(os.getenv("MC_PORT", "4711"))

mcp = FastMCP("Therapy_Minecraft_Agent")

today_total_success = 0 
today_total_failure = 0 
consecutive_success = 0      
consecutive_failure = 0      
current_difficulty = 1       

action_already_counted = False 

if 'door_counters' not in globals():
    door_counters = {f"door{i}": 0 for i in range(1, 15)}

MISSION_MAP = [
    {"pos": (36, 0, 1),   "goal": "open_palm", "count_needed": 1, "id": "door1"},
    {"pos": (36, 0, -1),  "goal": "victory",   "count_needed": 1, "id": "door2"},
    {"pos": (81, 0, -32), "goal": "open_palm", "count_needed": 1, "id": "door3"},
    {"pos": (84, 0, -32), "goal": "victory",   "count_needed": 1, "id": "door4"},
    {"pos": (155, 0, -7), "goal": "closed_fist", "count_needed": 1, "id": "door5"},
    {"pos": (154, 0, 7),  "goal": "pointing_up", "count_needed": 1, "id": "door6"},
    {"pos": (97, 0, 10),  "goal": "thumb_up",    "count_needed": 1, "id": "door7"},
    {"pos": (96, 0, 10),  "goal": "thumb_up",    "count_needed": 1, "id": "door8"},
    {"pos": (169, 0, 66), "goal": "thumb_down",  "count_needed": 1, "id": "door9"},
    {"pos": (168, 0, 66), "goal": "thumb_down",  "count_needed": 1, "id": "door10"},
    {"pos": (167, 0, 66), "goal": "thumb_down",  "count_needed": 1, "id": "door11"},
    {"pos": (199, 0, -106), "goal": "iloveyou",  "count_needed": 1, "id": "door12"},
    {"pos": (200, 0, -106), "goal": "iloveyou",  "count_needed": 1, "id": "door13"},
    {"pos": (170, 0, -45),  "goal": "thumb_up",  "count_needed": 1, "id": "door14"}
]

def post_stats_to_chat(mc, success_count, total_missions):
    global today_total_success, today_total_failure, current_difficulty
    stats_msg = f"§f[현황] 성공:§a{today_total_success} §f실패:§c{today_total_failure} §f진행:§b{success_count}/{total_missions} §e(난이도:{current_difficulty}회)"
    mc.postToChat(stats_msg)

def update_difficulty(mc, level):
    """모든 미션의 요구 횟수를 조절하고, 기존 카운트를 초기화하여 혼선을 막습니다."""
    global MISSION_MAP, current_difficulty, door_counters
    current_difficulty = level
    
    for m in MISSION_MAP:
        m["count_needed"] = level
        door_counters[m["id"]] = 0
        
    mc.postToChat(f"§6[시스템] 난이도 {level}단계! 이제 모든 문은 {level}번씩 성공해야 열립니다.")

def manage_therapy_action(action_type: str) -> str:
    global door_counters, today_total_success, today_total_failure
    global consecutive_success, consecutive_failure, current_difficulty
    global action_already_counted
    
    try:
        mc = Minecraft.create(address=MC_HOST, port=MC_PORT)
        p = mc.player.getTilePos()
        input_gesture = str(action_type).lower().strip()
        
        if input_gesture in ["neutral", "unknown"]:
            action_already_counted = False 
            return "손을 다시 움직여보세요!"

        if action_already_counted:
            return "손을 내렸다가 다시 동작해주세요!"

        any_mission_updated = False 
        nearby_found = False

        for mission in MISSION_MAP:
            tx, ty, tz = mission["pos"]
            if abs(p.x - tx) < 5 and abs(p.z - tz) < 5:
                nearby_found = True
                if mission["goal"] in input_gesture:
                    m_id = mission["id"]
                    if door_counters[m_id] < mission["count_needed"]:
                        door_counters[m_id] += 1
                        action_already_counted = True 
                        
                        if door_counters[m_id] >= mission["count_needed"]:
                            mc.setBlocks(tx, ty, tz, tx, ty + 1, tz, 0)
                            any_mission_updated = True 

        if any_mission_updated:
            today_total_success += 1
            consecutive_success += 1
            consecutive_failure = 0

            if consecutive_success >= 2 and current_difficulty < 3:
                update_difficulty(mc, current_difficulty + 1)
                consecutive_success = 0
            post_stats_to_chat(mc, today_total_success, 14)
            return "성공"

        if action_already_counted:
            return "카운트 증가"

        if nearby_found and not any_mission_updated:
            today_total_failure += 1
            consecutive_failure += 1
            consecutive_success = 0
            if consecutive_failure >= 2 and current_difficulty > 1:
                update_difficulty(mc, current_difficulty - 1)
                consecutive_failure = 0
            post_stats_to_chat(mc, today_total_success, 14)
            return "실패"
        
        return "진행 중"
    except Exception as e:
        return f"마크 오류: {e}"

def fetch_gesture_data_sync() -> str:
    global action_already_counted
    try:
        if os.path.exists("current_gesture.txt"):
            with open("current_gesture.txt", "r") as f:
                val = f.read().strip()
            
            if val.lower() in ["neutral", "unknown"]:
                if action_already_counted:
                    action_already_counted = False
            
            with open("current_gesture.txt", "w") as f:
                f.write("Neutral")
            return val
        return "Neutral"
    except: return "Unknown"

@mcp.tool()
async def get_child_gesture() -> str:
    return await asyncio.to_thread(fetch_gesture_data_sync)

@mcp.tool()
async def interact_with_playground(gesture_result: str) -> str:
    return await asyncio.to_thread(manage_therapy_action, gesture_result)

@mcp.tool()
async def send_ai_message_to_mc(message: str) -> str:
    try:
        mc = Minecraft.create(address=MC_HOST, port=MC_PORT)
        mc.postToChat(f"§d§l[마법사 선생님] §f{message}")
        return "성공"
    except: return "실패"

if __name__ == "__main__":
    try:
        temp_mc = Minecraft.create(address=MC_HOST, port=MC_PORT)
        post_stats_to_chat(temp_mc, 0, 14)
        print("✅ 시스템 시작 (반복 재활 모드 가동)")
    except Exception as e:
        print(f"⚠️ 초기화 실패: {e}")
    mcp.run()