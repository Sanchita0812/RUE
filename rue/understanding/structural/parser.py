import tree_sitter_python
from tree_sitter import Language, Parser
import os

class PythonParser:
    def __init__(self):
        self.language = Language(tree_sitter_python.language())
        self.parser = Parser(self.language)

    def parse_file(self, file_path: str, rel_path: str):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                code = f.read()
            tree = self.parser.parse(bytes(code, "utf8"))
            return self._extract_data(tree.root_node, rel_path, code)
        except Exception as e:
            print(f"Error parsing {file_path}: {e}")
            return [], []

    def _extract_data(self, root_node, rel_path: str, code: str):
        nodes = []
        edges = []
        
        # Helper to get text from node
        def get_text(node):
            if node is None:
                return ""
            return code[node.start_byte:node.end_byte]

        # Helper to extract docstring
        def get_docstring(body_node):
            if not body_node:
                return ""
            # In tree-sitter python, the first child of block might be an expression_statement with a string
            for child in body_node.children:
                if child.type == 'expression_statement':
                    first_child = child.children[0] if child.children else None
                    if first_child and first_child.type == 'string':
                        return get_text(first_child).strip('\'"')
                break # Only check the very first statement
            return ""

        # We will keep track of defined functions/classes in this file to link calls later
        # We need unique IDs for nodes. Format: "filepath:name"
        
        def traverse(node, parent_id=None):
            if node.type == 'function_definition':
                name_node = node.child_by_field_name('name')
                body_node = node.child_by_field_name('body')
                if name_node:
                    name = get_text(name_node)
                    node_id = f"{rel_path}:{name}"
                    docstring = get_docstring(body_node)
                    nodes.append({
                        "id": node_id,
                        "name": name,
                        "type": "FUNCTION",
                        "file": rel_path,
                        "docstring": docstring,
                        "metadata": {
                            "start_line": node.start_point[0] + 1,
                            "end_line": node.end_point[0] + 1
                        }
                    })
                    
                    # Edges for method inside class (simplification)
                    if parent_id:
                        edges.append({
                            "source": parent_id,
                            "target": node_id,
                            "type": "CONTAINS"
                        })
                        
                    # Traverse children for calls inside this function
                    for child in node.children:
                        traverse(child, parent_id=node_id)
                    return # Prevent double traversal

            elif node.type == 'class_definition':
                name_node = node.child_by_field_name('name')
                body_node = node.child_by_field_name('body')
                if name_node:
                    name = get_text(name_node)
                    node_id = f"{rel_path}:{name}"
                    docstring = get_docstring(body_node)
                    nodes.append({
                        "id": node_id,
                        "name": name,
                        "type": "CLASS",
                        "file": rel_path,
                        "docstring": docstring,
                        "metadata": {
                            "start_line": node.start_point[0] + 1,
                            "end_line": node.end_point[0] + 1
                        }
                    })
                    for child in node.children:
                        traverse(child, parent_id=node_id)
                    return
            
            elif node.type == 'call':
                func_node = node.child_by_field_name('function')
                if func_node and parent_id:
                    # func_node could be identifier or attribute (e.g. self.foo)
                    call_name = get_text(func_node)
                    # For a naive resolution, we'll just store the called name.
                    # The builder will link it across the codebase later.
                    edges.append({
                        "source": parent_id,
                        "target_name": call_name,
                        "type": "CALLS"
                    })

            for child in node.children:
                traverse(child, parent_id)

        traverse(root_node)
        return nodes, edges

import tree_sitter_javascript
import tree_sitter_typescript

class JavascriptParser:
    def __init__(self, is_typescript=False, is_tsx=False):
        if is_tsx:
            lang_func = tree_sitter_typescript.language_tsx()
        elif is_typescript:
            lang_func = tree_sitter_typescript.language_typescript()
        else:
            lang_func = tree_sitter_javascript.language()
            
        self.language = Language(lang_func)
        self.parser = Parser(self.language)

    def parse_file(self, file_path: str, rel_path: str):
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                code = f.read()
            tree = self.parser.parse(bytes(code, "utf8"))
            return self._extract_data(tree.root_node, rel_path, code)
        except Exception as e:
            print(f"Error parsing {file_path}: {e}")
            return [], []

    def _extract_data(self, root_node, rel_path: str, code: str):
        nodes = []
        edges = []
        
        def get_text(node):
            if node is None:
                return ""
            return code[node.start_byte:node.end_byte]

        def get_docstring(node):
            # Getting JS docstrings (JSDoc) is harder as they are comments before the node
            # For simplicity in this demo, we'll return empty string or just the node type
            return ""

        def traverse(node, parent_id=None):
            if node.type in ('function_declaration', 'arrow_function', 'method_definition'):
                name_node = node.child_by_field_name('name')
                if not name_node and node.type == 'method_definition':
                    name_node = node.child_by_field_name('name')
                
                name = get_text(name_node) if name_node else f"anon_{node.start_byte}"
                node_id = f"{rel_path}:{name}"
                
                nodes.append({
                    "id": node_id,
                    "name": name,
                    "type": "FUNCTION",
                    "file": rel_path,
                    "docstring": get_docstring(node),
                    "metadata": {
                        "start_line": node.start_point[0] + 1,
                        "end_line": node.end_point[0] + 1
                    }
                })
                
                if parent_id:
                    edges.append({
                        "source": parent_id,
                        "target": node_id,
                        "type": "CONTAINS"
                    })
                    
                for child in node.children:
                    traverse(child, parent_id=node_id)
                return

            elif node.type == 'class_declaration':
                name_node = node.child_by_field_name('name')
                if name_node:
                    name = get_text(name_node)
                    node_id = f"{rel_path}:{name}"
                    nodes.append({
                        "id": node_id,
                        "name": name,
                        "type": "CLASS",
                        "file": rel_path,
                        "docstring": get_docstring(node),
                        "metadata": {
                            "start_line": node.start_point[0] + 1,
                            "end_line": node.end_point[0] + 1
                        }
                    })
                    for child in node.children:
                        traverse(child, parent_id=node_id)
                    return
            
            elif node.type == 'call_expression':
                func_node = node.child_by_field_name('function')
                if func_node and parent_id:
                    call_name = get_text(func_node)
                    if "." in call_name:
                        call_name = call_name.split(".")[-1]
                    edges.append({
                        "source": parent_id,
                        "target_name": call_name,
                        "type": "CALLS"
                    })

            for child in node.children:
                traverse(child, parent_id)

        traverse(root_node)
        return nodes, edges
