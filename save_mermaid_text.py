from backend.ast_analyzer import analyze_code
import json
import re

with open('sample_e_commerce.py', 'r') as f:
    source = f.read()

analysis = analyze_code(source)
nodes = analysis['nodes']
edges = analysis['edges']

mermaidSrc = "graph TD;\n"
mermaidSrc += "classDef classNode fill:#1a1c29,stroke:#7b61ff,stroke-width:2px,color:#fff;\n"
mermaidSrc += "classDef funcNode fill:#232533,stroke:#00d4ff,stroke-width:1px,color:#fff;\n"
mermaidSrc += "classDef methodNode fill:#2d2054,stroke:#ff61a6,stroke-width:1px,color:#fff;\n"

subgraphs = {}
orphanNodes = []

def safe(s):
    return re.sub(r'[^a-zA-Z0-9]', '_', s)

for node in nodes:
    safeId = safe(node['id'])
    label = f'"{node["label"]}"'
    
    if node['type'] == 'class':
        subgraphs[node['id']] = {'id': safeId, 'label': label, 'children': []}
    elif node['type'] == 'method' and 'parent' in node:
        if node['parent'] not in subgraphs:
            subgraphs[node['parent']] = {'id': f'sg_{safe(node["parent"])}', 'label': f'"{node["parent"]}"', 'children': []}
        subgraphs[node['parent']]['children'].append(f'    {safeId}[{label}]:::methodNode;\n')
    else:
        orphanNodes.append(f'    {safeId}[{label}]:::funcNode;\n')

for sg_key, sg in subgraphs.items():
    mermaidSrc += f"subgraph {sg['id']} [{sg['label']}]\n"
    for c in sg['children']:
        mermaidSrc += c
    mermaidSrc += "end\n"
    mermaidSrc += f"style {sg['id']} fill:#1a1c29,stroke:#7b61ff,stroke-width:2px,color:#fff\n"

for n in orphanNodes:
    mermaidSrc += n

for edge in edges:
    mermaidSrc += f"{safe(edge['source'])} --> {safe(edge['target'])};\n"

with open('mermaid.txt', 'w', encoding='utf-8') as f:
    f.write(mermaidSrc)
