"""아직 아무도 맡지 않은 묶음 하나를 맡아 번호를 적는다. 남은 것이 없으면 아무것도 적지 않는다. take.py 묶음수"""
import sys,os,time,random
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from serve import put,names,RUN
time.sleep(random.uniform(0,6))
for i in range(int(sys.argv[1])):
    if i==0 or i%5==0:have=names('tts_en/claims')
    if f'{RUN}-{i}' in have:continue
    if put(f'tts_en/claims/{RUN}-{i}','1','영어 녹음 묶음 맡기'):print(i);break
