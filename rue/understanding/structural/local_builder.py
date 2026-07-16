import os
from typing import List, Dict
from rue.understanding.structural.parser import PythonParser, JavascriptParser

class LocalGraphBuilder:
    def __init__(self, repo_path: str, project_name: str):
        self.repo_path = repo_path
        self.project_name = project_name
        self.py_parser = PythonParser()
        self.js_parser = JavascriptParser()
        self.ts_parser = JavascriptParser(is_typescript=True)
        self.tsx_parser = JavascriptParser(is_tsx=True)
        self.raw_nodes = []
        self.raw_edges = []

    def build_graph(self):
        print(f"Building local semantic graph for {self.project_name} at {self.repo_path}...")
        all_edges = []
        
        # 1. Parse all files
        expanded_path = os.path.abspath(os.path.expanduser(self.repo_path))
        if not os.path.exists(expanded_path):
            print(f"Error: Path does not exist: {expanded_path}")
            return

        for root, dirs, files in os.walk(expanded_path):
            # Prune directories in-place to prevent os.walk from descending into them
            dirs[:] = [d for d in dirs if d not in ['.git', 'venv', 'node_modules', 'dist', 'build', '__pycache__']]
            
            for file in files:
                file_path = os.path.join(root, file)
                rel_path = os.path.relpath(file_path, expanded_path)
                
                parser = None
                if file.endswith('.py'):
                    parser = self.py_parser
                elif file.endswith('.js') or file.endswith('.jsx'):
                    parser = self.js_parser
                elif file.endswith('.ts'):
                    parser = self.ts_parser
                elif file.endswith('.tsx'):
                    parser = self.tsx_parser
                    
                if parser:
                    nodes, edges = parser.parse_file(file_path, rel_path)
                    self.raw_nodes.extend(nodes)
                    all_edges.extend(edges)

        # 2. Naive Edge Resolution
        # Create a map of name -> node_id for quick lookup
        node_map = {}
        for node in self.raw_nodes:
            name = node["name"]
            # If multiple functions have the same name, this will just pick the last one.
            # In a robust system, we would handle module scoping.
            node_map[name] = node["id"]
            
            # Also map dot-notation calls like `obj.method` -> `method`
            # For naive resolution, we just strip prefixes if needed.
            
        for edge in all_edges:
            if "target_name" in edge:
                target_name = edge["target_name"]
                
                # Handle `self.method` or `module.function` naively by splitting on '.'
                if "." in target_name:
                    target_name = target_name.split(".")[-1]
                    
                if target_name in node_map:
                    self.raw_edges.append({
                        "source": edge["source"],
                        "target": node_map[target_name],
                        "type": edge["type"]
                    })
            elif "target" in edge:
                # E.g. CONTAINS edges
                self.raw_edges.append(edge)

        print(f"Graph built successfully: {len(self.raw_nodes)} nodes, {len(self.raw_edges)} edges.")

    def get_nodes(self) -> List[Dict]:
        return self.raw_nodes

    def get_edges(self) -> List[Dict]:
        return self.raw_edges
