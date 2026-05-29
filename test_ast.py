from backend.ast_analyzer import analyze_code

test_code = """
class MyClass:
    def __init__(self):
        self.helper()
        
    def helper(self):
        print("Helping")

def main():
    obj = MyClass()
    test_func()

def test_func():
    pass
"""

result = analyze_code(test_code)
import json
print(json.dumps(result, indent=2))
