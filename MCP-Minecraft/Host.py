import asyncio
import os
import sys
import warnings
from dotenv import load_dotenv
import google.generativeai as genai
from google.ai.generativelanguage import Part, FunctionResponse

warnings.filterwarnings("ignore", category=FutureWarning)

from Client import MCPClientWrapper

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
genai.configure(api_key=GEMINI_API_KEY)

def sanitize_schema(schema):
    if isinstance(schema, dict):
        new_schema = {}
        for k, v in schema.items():
            if k in ["default", "title", "anyOf"]: continue
            if k == "type":
                if isinstance(v, str): new_schema[k] = v.upper()
                elif isinstance(v, list): 
                    valid = [t for t in v if t != "null"]
                    new_schema[k] = valid[0].upper() if valid else "STRING"
                continue
            if k == "properties":
                new_schema[k] = {pk: sanitize_schema(pv) for pk, pv in v.items()}
                continue
            if isinstance(v, dict): new_schema[k] = sanitize_schema(v)
            elif isinstance(v, list): new_schema[k] = [sanitize_schema(i) for i in v]
            else: new_schema[k] = v
        return new_schema
    return schema

async def main():
    client_wrapper = MCPClientWrapper(script_path="Server.py")

    print("\n" + "="*40)
    print("=== Modular MCP Host (Agent) Started ===")
    print("="*40)

    async with client_wrapper.connect() as mcp:
        caps = await mcp.get_capabilities()
        tools = caps["tools"]

        gemini_tools = [{
            "name": t.name,
            "description": t.description,
            "parameters": sanitize_schema(t.inputSchema)
        } for t in tools.tools]

        sys_instruct = f"""
        1. 너는 재활 치료를 돕는 '마법사 선생님 AI'야. 아이들에게 마법을 가르쳐주는 것처럼 따뜻하고 친절하게 말해줘.
        2. `get_child_gesture` 도구로 아이의 손동작을 수시로 확인해.
        3. 결과가 아래의 '마법 동작' 중 하나라면, 즉시 `interact_with_playground` 도구를 호출해. 
           (gesture_result 인자에 전달받은 동작 이름을 그대로 넣어줘)
           
           [인식 가능한 마법 동작 리스트]
           - open_palm (보자기), victory (가위), thumb_up (따봉), thumb_down (싫어요), 
             closed_fist (주먹), pointing_up (검지 세우기), iloveyou (사랑해)

        4. 동작이 'Neutral'이거나 인식되지 않는 경우에는 절대로 아무 말도 하지 말고 침묵을 유지해.
        5. `interact_with_playground`의 결과에 따라 마법사 선생님처럼 다르게 반응해줘:
           - "성공": 미션이 완전히 끝났어! 아주 크게 칭찬하고 "다음 장소로 가보자!"라고 말해줘.
           - "카운트 증가": 동작은 맞았지만 문을 열려면 한 번 더 해야 해. "우와, 마법 에너지가 차오르고 있어! 한 번 더 해볼까?" 처럼 아이가 동작을 반복하도록 격려해줘.
           - "손을 내렸다가 다시 동작해주세요!": 아이가 손을 계속 들고 있어서 다음 인식이 안 돼. "마법 지팡이를 잠시 내렸다가 다시 휘둘러보자!"라고 안내해줘.
           - "실패": 동작이 틀렸거나 장소가 아니야. "괜찮아, 다시 한 번 천천히 도전해볼까?"라고 응원해줘.
        6. 모든 칭찬, 격려, 코칭 멘트는 반드시 `send_ai_message_to_mc` 도구를 호출해서 마인크래프트 채팅창에 보라색 글씨로 띄워줘.
        """

        model = genai.GenerativeModel(
            model_name='gemini-2.0-flash',
            tools=gemini_tools,
            system_instruction=sys_instruct
        )

        chat = model.start_chat(enable_automatic_function_calling=False)
        loop_count = 0 

        print("\n[시스템] 재활 치료 지원 모드 가동 (실시간 스택 관리 포함)")
        
        while True:
            automated_prompt = "아이의 현재 동작을 확인하고, 동작이 감지되면 즉시 마인크래프트 시설을 작동시켜줘."
            
            loop_count += 1
            if loop_count > 8:
                chat = model.start_chat(enable_automatic_function_calling=False)
                loop_count = 0
                print("\n[시스템] AI의 기억(스택)을 정리하여 최적화했습니다.")

            try:
                response = await chat.send_message_async(automated_prompt)

                while True:
                    if not response or not response.candidates or len(response.candidates) == 0:
                        break
                    
                    candidate = response.candidates[0]
                    if not candidate.content or not candidate.content.parts:
                        break

                    parts = candidate.content.parts
                    fc_part = next((p for p in parts if p.function_call), None)
                    
                    if not fc_part:
                        break 
                    
                    fc = fc_part.function_call
                    print(f"\n -> [재활 보조] 도구 호출됨: {fc.name}") 

                    result = await mcp.call_tool(fc.name, dict(fc.args))
                    
                    content = "결과 없음"
                    if hasattr(result, 'content') and isinstance(result.content, list) and len(result.content) > 0:
                        content = result.content[0].text if hasattr(result.content[0], 'text') else str(result.content[0])
                    
                    print(f"   [결과]: {content}")

                    resp_part = Part(function_response=FunctionResponse(
                        name=fc.name, response={"result": content}
                    ))
                    response = await chat.send_message_async(resp_part)
                    continue 

                try:
                    if response.candidates and response.candidates[0].content.parts:
                        final_text = response.text.strip()
                        if final_text:
                            print(f"\n[마법사 선생님]: {final_text}")
                except:
                    pass

                await asyncio.sleep(1.2) 

            except Exception as e:
                print(f"\n[Host Error] {e} - 시스템을 재시작합니다.")
                chat = model.start_chat(enable_automatic_function_calling=False)
                await asyncio.sleep(2)
                

if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[시스템] 사용자에 의해 종료되었습니다.")
    except Exception as e:
        print(f"\n[치명적 오류] 실행 실패: {e}")