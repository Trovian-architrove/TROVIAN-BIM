"""Run from the repository root with Python 3."""
import os, sys, json
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'TROVIAN.extension','lib'))
from trovian import export

def load():
    with open('samples/project.json',encoding='utf8') as f:
        return json.load(f)

if __name__ == '__main__':
    print(export(os.getcwd(),**load()))
