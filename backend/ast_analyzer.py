import ast

class CodeVisitor(ast.NodeVisitor):
    def __init__(self):
        self.current_class = None
        self.current_function = None
        
        # Store definitions
        self.classes = []
        self.functions = []
        self.methods = []
        
        # Store calls (source_node_id -> list of called function names)
        # It's hard to resolve exactly which function is called statically in Python,
        # so we'll just track the name of the called function and link if we have a definition for it.
        self.calls = [] # tuples of (caller_id, callee_name)

    def visit_ClassDef(self, node):
        prev_class = self.current_class
        class_id = node.name
        self.classes.append({"id": class_id, "name": node.name})
        self.current_class = class_id
        self.generic_visit(node)
        self.current_class = prev_class

    def visit_FunctionDef(self, node):
        prev_func = self.current_function
        
        if self.current_class:
            func_id = f"{self.current_class}.{node.name}"
            self.methods.append({"id": func_id, "name": node.name, "class_id": self.current_class})
        else:
            func_id = node.name
            self.functions.append({"id": func_id, "name": node.name})
            
        self.current_function = func_id
        self.generic_visit(node)
        self.current_function = prev_func

    def visit_AsyncFunctionDef(self, node):
        self.visit_FunctionDef(node)

    def visit_Call(self, node):
        if self.current_function:
            # Try to get the name of the function being called
            callee_name = None
            if isinstance(node.func, ast.Name):
                callee_name = node.func.id
            elif isinstance(node.func, ast.Attribute):
                callee_name = node.func.attr
            
            if callee_name:
                self.calls.append({
                    "caller": self.current_function,
                    "callee_name": callee_name
                })
        self.generic_visit(node)

def analyze_code(source_code: str):
    try:
        tree = ast.parse(source_code)
    except SyntaxError as e:
        return {"error": str(e)}
        
    visitor = CodeVisitor()
    visitor.visit(tree)
    
    # Resolve calls to defined functions/methods
    # We'll create a simple graph
    
    defined_names = {}
    for f in visitor.functions:
        defined_names[f['name']] = f['id']
    for m in visitor.methods:
        defined_names[m['name']] = m['id'] # if multiple methods have same name, this will keep the last one. It's a limitation of static AST.
        
    nodes = []
    for c in visitor.classes:
        nodes.append({"id": c['id'], "label": c['name'], "type": "class"})
    for f in visitor.functions:
        nodes.append({"id": f['id'], "label": f['name'] + "()", "type": "function"})
    for m in visitor.methods:
        nodes.append({"id": m['id'], "label": m['name'] + "()", "type": "method", "parent": m['class_id']})
        
    edges = []
    # Deduplicate edges
    seen_edges = set()
    for call in visitor.calls:
        caller = call['caller']
        callee_name = call['callee_name']
        
        if callee_name in defined_names:
            callee_id = defined_names[callee_name]
            edge = (caller, callee_id)
            if edge not in seen_edges:
                seen_edges.add(edge)
                edges.append({"source": caller, "target": callee_id})
                
    return {
        "nodes": nodes,
        "edges": edges
    }
