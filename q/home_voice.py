"""voice.py를 애플 GPU(mps)에서 돌린다. 만드는 방법, 목소리, 검사 기준은 같다"""
import os,sys
os.environ.setdefault('DEV','mps');os.environ.setdefault('PYTORCH_ENABLE_MPS_FALLBACK','1')
import voice as V
V.cpu=lambda:(os.environ.get('KIND','f16'),int(os.environ.get('BATCH','4')));V.main()
