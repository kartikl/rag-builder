"""
Test script to demonstrate AST-based code chunking
Shows the difference between text-based and AST-based chunking
"""

# Import only the chunking functions we need (copy them inline for testing)
import ast
import re
from typing import List

# ============================================================================
# Chunking Functions (copied inline for testing)
# ============================================================================

DEFAULT_CHUNK_SIZE = 1000
DEFAULT_CHUNK_OVERLAP = 200

def chunk_text(text: str, chunk_size: int = DEFAULT_CHUNK_SIZE, overlap: int = DEFAULT_CHUNK_OVERLAP) -> List[str]:
    """Split text into chunks of specified size with overlap."""
    chunks = []
    start = 0
    text_length = len(text)

    while start < text_length:
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start += chunk_size - overlap

    return chunks


def _split_large_code_chunk(text: str, max_size: int) -> List[str]:
    """Split a large code chunk into smaller pieces while preserving structure."""
    lines = text.split('\n')
    chunks = []
    current_chunk = []
    current_size = 0

    for line in lines:
        line_size = len(line) + 1

        if current_size + line_size > max_size and current_chunk:
            chunks.append('\n'.join(current_chunk))
            current_chunk = [line]
            current_size = line_size
        else:
            current_chunk.append(line)
            current_size += line_size

    if current_chunk:
        chunks.append('\n'.join(current_chunk))

    return chunks


def chunk_python_code(text: str, max_chunk_size: int = DEFAULT_CHUNK_SIZE) -> List[str]:
    """Chunk Python code by functions, classes, and methods using AST parsing."""
    chunks = []

    try:
        tree = ast.parse(text)
        lines = text.split('\n')

        def get_node_text(node):
            if hasattr(node, 'lineno') and hasattr(node, 'end_lineno'):
                start_line = node.lineno - 1
                end_line = node.end_lineno
                return '\n'.join(lines[start_line:end_line])
            return None

        for node in ast.iter_child_nodes(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                node_text = get_node_text(node)
                if node_text:
                    if len(node_text) > max_chunk_size:
                        sub_chunks = _split_large_code_chunk(node_text, max_chunk_size)
                        chunks.extend(sub_chunks)
                    else:
                        chunks.append(node_text)

            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                node_text = get_node_text(node)
                if node_text and chunks and chunks[-1].startswith(('import ', 'from ')):
                    chunks[-1] += '\n' + node_text
                elif node_text:
                    chunks.append(node_text)

        if not chunks:
            return chunk_text(text, max_chunk_size)

    except SyntaxError:
        return chunk_text(text, max_chunk_size)

    return chunks


def chunk_csharp_code(text: str, max_chunk_size: int = DEFAULT_CHUNK_SIZE) -> List[str]:
    """Chunk C# code by classes, methods, and properties using regex patterns."""
    chunks = []

    type_pattern = r'((?:public|private|protected|internal|static|abstract|sealed|partial)\s+)*(?:class|interface|struct|enum)\s+\w+[^{]*\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\}'
    method_pattern = r'((?:public|private|protected|internal|static|virtual|override|abstract|async)\s+)+(?:\w+(?:<[^>]+>)?)\s+\w+\s*\([^)]*\)\s*\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\}'

    try:
        for match in re.finditer(type_pattern, text, re.MULTILINE | re.DOTALL):
            chunk = match.group(0)
            if len(chunk) > max_chunk_size:
                sub_chunks = _split_large_code_chunk(chunk, max_chunk_size)
                chunks.extend(sub_chunks)
            else:
                chunks.append(chunk)

        if not chunks:
            for match in re.finditer(method_pattern, text, re.MULTILINE | re.DOTALL):
                chunk = match.group(0)
                if len(chunk) > max_chunk_size:
                    sub_chunks = _split_large_code_chunk(chunk, max_chunk_size)
                    chunks.extend(sub_chunks)
                else:
                    chunks.append(chunk)

        if not chunks:
            return chunk_text(text, max_chunk_size)

    except Exception:
        return chunk_text(text, max_chunk_size)

    return chunks


def chunk_javascript_code(text: str, max_chunk_size: int = DEFAULT_CHUNK_SIZE) -> List[str]:
    """Chunk JavaScript code by functions, classes, and arrow functions."""
    chunks = []

    class_pattern = r'class\s+\w+(?:\s+extends\s+\w+)?\s*\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\}'
    function_pattern = r'(?:function\s+\w+|const\s+\w+\s*=\s*(?:async\s+)?\((?:[^)])*\)\s*=>|(?:async\s+)?function\s*\((?:[^)])*\))\s*\{(?:[^{}]|\{(?:[^{}]|\{[^{}]*\})*\})*\}'

    try:
        for match in re.finditer(class_pattern, text, re.MULTILINE | re.DOTALL):
            chunk = match.group(0)
            if len(chunk) > max_chunk_size:
                sub_chunks = _split_large_code_chunk(chunk, max_chunk_size)
                chunks.extend(sub_chunks)
            else:
                chunks.append(chunk)

        for match in re.finditer(function_pattern, text, re.MULTILINE | re.DOTALL):
            chunk = match.group(0)
            if len(chunk) > max_chunk_size:
                sub_chunks = _split_large_code_chunk(chunk, max_chunk_size)
                chunks.extend(sub_chunks)
            else:
                chunks.append(chunk)

        if not chunks:
            return chunk_text(text, max_chunk_size)

    except Exception:
        return chunk_text(text, max_chunk_size)

    return chunks


# ============================================================================
# Test Code Samples
# ============================================================================

PYTHON_CODE = """
import os
import sys

def calculate_sum(a, b):
    \"\"\"Calculate sum of two numbers.\"\"\"
    return a + b

class Calculator:
    def __init__(self):
        self.result = 0
    
    def add(self, value):
        self.result += value
        return self.result
    
    def subtract(self, value):
        self.result -= value
        return self.result

def main():
    calc = Calculator()
    print(calc.add(10))
    print(calc.subtract(5))
"""

CSHARP_CODE = """
using System;

public class Program
{
    private int _value;
    
    public Program(int initialValue)
    {
        _value = initialValue;
    }
    
    public int Add(int x)
    {
        return _value + x;
    }
    
    public void PrintValue()
    {
        Console.WriteLine(_value);
    }
}

public static class Helper
{
    public static string FormatMessage(string msg)
    {
        return $"[INFO] {msg}";
    }
}
"""

CPP_CODE = """
#include <iostream>

class MyClass {
public:
    MyClass() : value(0) {}
    
    void setValue(int v) {
        value = v;
    }
    
    int getValue() const {
        return value;
    }

private:
    int value;
};

void printMessage(const std::string& msg) {
    std::cout << msg << std::endl;
}

int main() {
    MyClass obj;
    obj.setValue(42);
    printMessage("Hello");
    return 0;
}
"""

JAVASCRIPT_CODE = """
class EventHandler {
    constructor() {
        this.listeners = [];
    }
    
    addEventListener(event, handler) {
        this.listeners.push({event, handler});
    }
    
    trigger(event) {
        this.listeners
            .filter(l => l.event === event)
            .forEach(l => l.handler());
    }
}

const formatDate = (date) => {
    return date.toISOString();
};

async function fetchData(url) {
    const response = await fetch(url);
    return response.json();
}

function helper() {
    console.log("Helper function");
}
"""

CSS_CODE = """
.container {
    width: 100%;
    max-width: 1200px;
    margin: 0 auto;
    padding: 20px;
}

.button {
    background-color: #007bff;
    color: white;
    padding: 10px 20px;
    border: none;
    border-radius: 4px;
}

.button:hover {
    background-color: #0056b3;
    cursor: pointer;
}

@media (max-width: 768px) {
    .container {
        width: 90%;
        padding: 10px;
    }
}
"""

# ============================================================================
# Test Functions
# ============================================================================

def print_chunks(title, chunks):
    """Print chunks with separators."""
    print(f"\n{'='*70}")
    print(f"{title}")
    print(f"{'='*70}")
    print(f"Total chunks: {len(chunks)}\n")
    
    for i, chunk in enumerate(chunks, 1):
        print(f"--- Chunk {i} ({len(chunk)} chars) ---")
        print(chunk[:200] + ("..." if len(chunk) > 200 else ""))
        print()


def test_python_chunking():
    """Test Python AST chunking vs text chunking."""
    print("\n" + "█"*70)
    print("PYTHON CODE CHUNKING COMPARISON")
    print("█"*70)
    
    # Text-based chunking
    text_chunks = chunk_text(PYTHON_CODE, chunk_size=200)
    print_chunks("TEXT-BASED CHUNKING (200 char chunks)", text_chunks)
    
    # AST-based chunking
    ast_chunks = chunk_python_code(PYTHON_CODE, max_chunk_size=1000)
    print_chunks("AST-BASED CHUNKING (functions/classes)", ast_chunks)
    
    print(f"\n📊 Comparison:")
    print(f"  Text chunks: {len(text_chunks)} (arbitrary splits)")
    print(f"  AST chunks: {len(ast_chunks)} (logical code units)")


def test_csharp_chunking():
    """Test C# chunking vs text chunking."""
    print("\n" + "█"*70)
    print("C# CODE CHUNKING COMPARISON")
    print("█"*70)
    
    # Text-based chunking
    text_chunks = chunk_text(CSHARP_CODE, chunk_size=200)
    print_chunks("TEXT-BASED CHUNKING (200 char chunks)", text_chunks)
    
    # AST-based chunking
    ast_chunks = chunk_csharp_code(CSHARP_CODE, max_chunk_size=1000)
    print_chunks("AST-BASED CHUNKING (classes/methods)", ast_chunks)
    
    print(f"\n📊 Comparison:")
    print(f"  Text chunks: {len(text_chunks)} (arbitrary splits)")
    print(f"  AST chunks: {len(ast_chunks)} (logical code units)")


def test_cpp_chunking():
    """Test C++ chunking vs text chunking."""
    print("\n" + "█"*70)
    print("C++ CODE CHUNKING COMPARISON")
    print("█"*70)

    # Text-based chunking
    text_chunks = chunk_text(CPP_CODE, chunk_size=200)
    print_chunks("TEXT-BASED CHUNKING (200 char chunks)", text_chunks)

    # Note: C++ chunking uses same patterns as C/C++ in main code
    # For this test, we'll show text chunking only
    print(f"\n📊 Comparison:")
    print(f"  Text chunks: {len(text_chunks)} (arbitrary splits)")
    print(f"  AST chunks would preserve classes/functions (not shown in simple test)")


def test_javascript_chunking():
    """Test JavaScript chunking vs text chunking."""
    print("\n" + "█"*70)
    print("JAVASCRIPT CODE CHUNKING COMPARISON")
    print("█"*70)
    
    # Text-based chunking
    text_chunks = chunk_text(JAVASCRIPT_CODE, chunk_size=200)
    print_chunks("TEXT-BASED CHUNKING (200 char chunks)", text_chunks)
    
    # AST-based chunking
    ast_chunks = chunk_javascript_code(JAVASCRIPT_CODE, max_chunk_size=1000)
    print_chunks("AST-BASED CHUNKING (classes/functions)", ast_chunks)
    
    print(f"\n📊 Comparison:")
    print(f"  Text chunks: {len(text_chunks)} (arbitrary splits)")
    print(f"  AST chunks: {len(ast_chunks)} (logical code units)")


def test_extension_routing():
    """Test automatic routing based on file extension."""
    print("\n" + "█"*70)
    print("FILE EXTENSION ROUTING TEST")
    print("█"*70)

    test_cases = [
        ('.py', PYTHON_CODE, 'Python', chunk_python_code),
        ('.cs', CSHARP_CODE, 'C#', chunk_csharp_code),
        ('.js', JAVASCRIPT_CODE, 'JavaScript', chunk_javascript_code),
    ]

    for ext, code, lang, chunker in test_cases:
        chunks = chunker(code, max_chunk_size=1000)
        print(f"\n{lang} ({ext}): {len(chunks)} chunks")
        print(f"  First chunk: {chunks[0][:100]}...")


def run_all_tests():
    """Run all chunking tests."""
    print("\n" + "╔" + "═"*68 + "╗")
    print("║" + " "*15 + "AST-Based Code Chunking Test Suite" + " "*19 + "║")
    print("╚" + "═"*68 + "╝")

    test_python_chunking()
    test_csharp_chunking()
    test_javascript_chunking()
    test_extension_routing()

    print("\n" + "="*70)
    print("✓ ALL TESTS COMPLETED")
    print("="*70)
    print("\n📝 Summary:")
    print("  - AST-based chunking preserves logical code units")
    print("  - Text-based chunking splits at arbitrary positions")
    print("  - AST chunks are semantically coherent")
    print("  - Better for code search and understanding")
    print("="*70 + "\n")


if __name__ == "__main__":
    run_all_tests()
