#!/usr/bin/env python3
"""
Python Code Analyzer Tool

This tool takes a piece of Python code as input, identifies syntax or logic errors,
explains them in simple terms, and provides a corrected version with best practice tips.
"""

import ast
import sys
import re
from typing import List, Tuple, Dict, Any, Optional


class CodeAnalyzer:
    """
    A class to analyze Python code for syntax and logic errors.
    """

    def __init__(self):
        self.errors = []
        self.warnings = []
        self.best_practices = []

    def analyze_code(self, code: str) -> Dict[str, Any]:
        """
        Analyze the provided Python code for errors and best practices.

        Args:
            code: The Python code to analyze

        Returns:
            A dictionary containing errors, warnings, best practices, and corrected code
        """
        self.errors = []
        self.warnings = []
        self.best_practices = []

        # Check for syntax errors first
        syntax_errors = self._check_syntax_errors(code)
        if syntax_errors:
            return {
                'errors': syntax_errors,
                'warnings': [],
                'best_practices': [],
                'corrected_code': code
            }

        try:
            tree = ast.parse(code)
        except SyntaxError:
            # This shouldn't happen since we already checked syntax, but just in case
            return {
                'errors': [{'type': 'Syntax Error', 'message': 'Invalid Python syntax', 'line': 0}],
                'warnings': [],
                'best_practices': [],
                'corrected_code': code
            }

        # Check for logic errors and best practices
        self._check_logic_errors(tree, code)
        self._check_best_practices(tree, code)

        # Generate corrected code
        corrected_code = self._generate_corrected_code(code)

        return {
            'errors': self.errors,
            'warnings': self.warnings,
            'best_practices': self.best_practices,
            'corrected_code': corrected_code
        }

    def _check_syntax_errors(self, code: str) -> List[Dict[str, Any]]:
        """
        Check for syntax errors in the provided code.

        Args:
            code: The Python code to check

        Returns:
            A list of syntax errors if found, otherwise an empty list
        """
        try:
            ast.parse(code)
            return []
        except SyntaxError as e:
            return [{
                'type': 'Syntax Error',
                'message': f"{e.msg} at line {e.lineno}",
                'line': e.lineno or 0,
                'explanation': self._explain_syntax_error(e.msg)
            }]

    def _explain_syntax_error(self, error_msg: str) -> str:
        """
        Provide a simple explanation for a syntax error.

        Args:
            error_msg: The syntax error message

        Returns:
            A simple explanation of the error
        """
        explanations = {
            'invalid syntax': "This usually means you're missing a colon, parenthesis, bracket, or quote.",
            'unexpected EOF while parsing': "It looks like your code is incomplete. Check if you have unclosed parentheses, brackets, or quotes.",
            'EOL while scanning string literal': "You have an unclosed string. Make sure every opening quote has a closing quote.",
            'invalid syntax. Perhaps you forgot a comma?': "You might be missing a comma between items in a list, tuple, or function arguments.",
            'unmatched': "You have unmatched parentheses, brackets, or braces. Make sure they come in pairs.",
        }

        for error, explanation in explanations.items():
            if error in error_msg.lower():
                return explanation

        return "This is a syntax error. Check for missing colons, parentheses, quotes, or incorrect indentation."

    def _check_logic_errors(self, tree: ast.AST, code: str) -> None:
        """
        Check for common logic errors in the code.

        Args:
            tree: The AST of the code
            code: The original code
        """
        lines = code.split('\n')

        # Walk through all nodes in the AST
        for node in ast.walk(tree):
            # Check for assignment instead of comparison in if statements
            if isinstance(node, ast.If):
                self._check_if_conditions(node, lines)

            # Check for assignment instead of comparison in while statements
            elif isinstance(node, ast.While):
                self._check_while_conditions(node, lines)
                self._check_infinite_loop(node)

            # Check for assignment in comparisons
            elif isinstance(node, ast.Compare):
                self._check_comparison_operands(node)

            # Check for unused variables
            elif isinstance(node, ast.Assign):
                self._check_unused_variables(node, tree)

            # Check for potential NameError issues
            elif isinstance(node, ast.Name):
                self._check_name_usage(node, tree, code)

            # Check for incorrect exception handling
            elif isinstance(node, ast.ExceptHandler):
                self._check_exception_handler(node)

            # Check for mutable default arguments
            elif isinstance(node, ast.FunctionDef):
                self._check_mutable_default_args(node)

    def _check_if_conditions(self, node: ast.If, lines: List[str]) -> None:
        """
        Check if conditions for common logic errors like assignment instead of comparison.
        """
        # Check for assignment inside condition
        for child_node in ast.walk(node.test):
            if isinstance(child_node, ast.Assign):
                self.errors.append({
                    'type': 'Logic Error',
                    'message': f"Assignment (=) used instead of comparison (==) in if condition at line {node.lineno}",
                    'line': node.lineno,
                    'explanation': "You used = (assignment) instead of == (comparison) in your if condition. This will assign a value rather than compare it."
                })
            elif isinstance(child_node, ast.AugAssign):
                self.errors.append({
                    'type': 'Logic Error',
                    'message': f"Augmented assignment (e.g., +=, -=) used in if condition at line {node.lineno}",
                    'line': node.lineno,
                    'explanation': "You used an augmented assignment operator in an if condition. This will modify the variable rather than just comparing it."
                })

    def _check_while_conditions(self, node: ast.While, lines: List[str]) -> None:
        """
        Check while conditions for common logic errors.
        """
        # Check for assignment inside condition
        for child_node in ast.walk(node.test):
            if isinstance(child_node, ast.Assign):
                self.errors.append({
                    'type': 'Logic Error',
                    'message': f"Assignment (=) used instead of comparison (==) in while condition at line {node.lineno}",
                    'line': node.lineno,
                    'explanation': "You used = (assignment) instead of == (comparison) in your while condition. This will assign a value rather than compare it."
                })
            elif isinstance(child_node, ast.AugAssign):
                self.errors.append({
                    'type': 'Logic Error',
                    'message': f"Augmented assignment (e.g., +=, -=) used in while condition at line {node.lineno}",
                    'line': node.lineno,
                    'explanation': "You used an augmented assignment operator in a while condition. This will modify the variable rather than just comparing it."
                })

    def _check_comparison_operands(self, node: ast.Compare) -> None:
        """
        Check comparison operations for potential logic errors.
        """
        # Check for comparisons that will always be True or False
        if len(node.ops) == 1:
            op = node.ops[0]
            left = node.left
            right = node.comparators[0]

            # Check for comparing a variable to itself with != (always False) or == (always True)
            if (isinstance(op, ast.NotEq) or isinstance(op, ast.Eq)) and \
               isinstance(left, ast.Name) and isinstance(right, ast.Name) and \
               left.id == right.id:
                always_true = isinstance(op, ast.Eq)
                self.errors.append({
                    'type': 'Logic Error',
                    'message': f"Variable '{left.id}' compared to itself at line {node.lineno}",
                    'line': node.lineno,
                    'explanation': f"Comparing a variable to itself with {'==' if always_true else '!='} will always be {'True' if always_true else 'False'}."
                })

    def _check_infinite_loop(self, node: ast.While) -> None:
        """
        Check while loops for potential infinite loop conditions.
        """
        # Check for while True without break
        if isinstance(node.test, ast.Constant) and node.test.value is True:
            has_break = any(isinstance(n, ast.Break) for n in ast.walk(node))
            has_return = any(isinstance(n, ast.Return) for n in ast.walk(node))
            if not has_break and not has_return:
                self.errors.append({
                    'type': 'Logic Error',
                    'message': f"Infinite loop at line {node.lineno} (while True without break or return)",
                    'line': node.lineno,
                    'explanation': "You have a 'while True' loop without a break or return statement. This will run forever."
                })

    def _check_unused_variables(self, node: ast.Assign, tree: ast.AST) -> None:
        """
        Check for variables that are assigned but never used.
        """
        # This is a simplified check - in a real implementation,
        # we'd need more sophisticated data flow analysis
        for target in node.targets:
            if isinstance(target, ast.Name):
                var_name = target.id
                # Count how many times the variable is used (excluding the assignment)
                usage_count = 0
                for n in ast.walk(tree):
                    if (isinstance(n, ast.Name) and
                        n.id == var_name and
                        isinstance(n.ctx, ast.Load)):
                        usage_count += 1

                if usage_count == 0:
                    self.warnings.append({
                        'type': 'Best Practice',
                        'message': f"Variable '{var_name}' is assigned but never used",
                        'line': node.lineno,
                        'explanation': f"The variable '{var_name}' is assigned a value but is never used later in the code.",
                        'tip': f"Consider removing the assignment of '{var_name}' if it's not needed."
                    })

    def _check_name_usage(self, node: ast.Name, tree: ast.AST, code: str) -> None:
        """
        Check for potential NameError issues.
        """
        if isinstance(node.ctx, ast.Load):  # Variable is being read
            # Check if the variable name looks like it might be a typo of a common variable
            if node.id.lower() in ['true', 'false']:  # Common typo for True/False
                if node.id not in ['True', 'False']:
                    self.errors.append({
                        'type': 'Logic Error',
                        'message': f"Possible typo: '{node.id}' should be '{node.id.capitalize()}' at line {node.lineno}",
                        'line': node.lineno,
                        'explanation': f"'{node.id}' is not defined. Did you mean '{node.id.capitalize()}' (the boolean value)?"
                    })

    def _check_exception_handler(self, node: ast.ExceptHandler) -> None:
        """
        Check exception handlers for common issues.
        """
        if node.type is None:  # Bare except
            self.best_practices.append({
                'type': 'Best Practice',
                'message': f"Bare except clause at line {node.lineno}",
                'line': node.lineno,
                'explanation': "Using 'except:' without specifying an exception type catches all exceptions, including system exits.",
                'tip': "Specify the exception type you want to catch (e.g., 'except ValueError:') or at least 'except Exception:'"
            })

    def _check_mutable_default_args(self, node: ast.FunctionDef) -> None:
        """
        Check for mutable default arguments which can cause issues.
        """
        for arg, default in zip(node.args.args[-len(node.args.defaults):], node.args.defaults):
            if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                self.errors.append({
                    'type': 'Logic Error',
                    'message': f"Mutable default argument '{arg.arg}' in function '{node.name}' at line {node.lineno}",
                    'line': node.lineno,
                    'explanation': f"Using a mutable object ({type(default).__name__}) as a default argument can lead to unexpected behavior because the same object is reused across function calls."

    def _check_infinite_loop(self, node: ast.While) -> None:
        """
        Check while loops for potential infinite loop conditions.
        """
        # Check for while True without break
        if isinstance(node.test, ast.Constant) and node.test.value is True:
            has_break = any(isinstance(n, ast.Break) for n in ast.walk(node))
            if not has_break:
                self.warnings.append({
                    'type': 'Potential Infinite Loop',
                    'message': f"Possible infinite loop at line {node.lineno}",
                    'line': node.lineno,
                    'explanation': "You have a 'while True' loop without a break statement. This could run forever unless there's a break inside."
                })

    def _check_unused_variables(self, node: ast.Assign, tree: ast.AST) -> None:
        """
        Check for variables that are assigned but never used.
        """
        # This is a simplified check - in a real implementation,
        # we'd need more sophisticated data flow analysis
        pass

    def _check_name_usage(self, node: ast.Name, tree: ast.AST) -> None:
        """
        Check for potential NameError issues.
        """
        if isinstance(node.ctx, ast.Load):  # Variable is being read
            # In a full implementation, we'd check if the variable was defined before this point
            pass

    def _check_best_practices(self, tree: ast.AST, code: str) -> None:
        """
        Check for best practice violations.

        Args:
            tree: The AST of the code
            code: The original code
        """
        lines = code.split('\n')

        for node in ast.walk(tree):
            # Check for function without docstring
            if isinstance(node, ast.FunctionDef) and len(node.body) > 0:
                has_docstring = (isinstance(node.body[0], ast.Expr) and
                                isinstance(node.body[0].value, ast.Str))
                if not has_docstring:
                    self.best_practices.append({
                        'type': 'Best Practice',
                        'message': f"Function '{node.name}' at line {node.lineno} should have a docstring",
                        'line': node.lineno,
                        'explanation': f"The function '{node.name}' doesn't have a docstring explaining what it does.",
                        'tip': "Add a docstring to explain what the function does, its parameters, and return value."
                    })

            # Check for class without docstring
            if isinstance(node, ast.ClassDef) and len(node.body) > 0:
                has_docstring = (isinstance(node.body[0], ast.Expr) and
                                isinstance(node.body[0].value, ast.Str))
                if not has_docstring:
                    self.best_practices.append({
                        'type': 'Best Practice',
                        'message': f"Class '{node.name}' at line {node.lineno} should have a docstring",
                        'line': node.lineno,
                        'explanation': f"The class '{node.name}' doesn't have a docstring explaining what it represents.",
                        'tip': "Add a docstring to explain the purpose of the class and its main functionality."
                    })

            # Check for magic numbers
            if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
                if abs(node.value) > 10 and not self._is_exception_context(node, tree, code):
                    self.best_practices.append({
                        'type': 'Best Practice',
                        'message': f"Magic number {node.value} found at line {node.lineno}",
                        'line': node.lineno,
                        'explanation': f"The number {node.value} is used directly in the code without explanation.",
                        'tip': f"Consider defining {node.value} as a named constant to improve readability and maintainability."
                    })

            # Check for variables with single letter names (except in appropriate contexts)
            if isinstance(node, ast.Name) and len(node.id) == 1 and node.id not in ['i', 'j', 'k', 'x', 'y', 'z']:
                if isinstance(node.ctx, ast.Store):  # Variable is being assigned to
                    # Check if it's in a loop context (acceptable for loop variables)
                    is_loop_var = self._is_loop_variable(node, tree)
                    if not is_loop_var:
                        self.best_practices.append({
                            'type': 'Best Practice',
                            'message': f"Single letter variable '{node.id}' at line {node.lineno}",
                            'line': node.lineno,
                            'explanation': f"The variable name '{node.id}' is not descriptive.",
                            'tip': "Use more descriptive variable names to make your code easier to understand."
                        })

            # Check for print statements in functions (not recommended for reusable code)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'print':
                # Check if this print statement is inside a function
                if self._is_inside_function(node, tree):
                    self.best_practices.append({
                        'type': 'Best Practice',
                        'message': f"Print statement in function at line {node.lineno}",
                        'line': node.lineno,
                        'explanation': "Using print statements in functions makes them less reusable.",
                        'tip': "Consider returning values instead of printing them, or make printing optional with a parameter."
                    })

    def _is_exception_context(self, node: ast.Constant, tree: ast.AST, code: str) -> bool:
        """
        Check if the constant is in a context where it's not considered a magic number.
        """
        # Check if the constant is part of a range() call, which often uses small numbers
        for parent_node in ast.walk(tree):
            if hasattr(parent_node, 'lineno') and parent_node.lineno == node.lineno:
                if (isinstance(parent_node, ast.Call) and
                    isinstance(parent_node.func, ast.Name) and
                    parent_node.func.id == 'range'):
                    return True
        return False

    def _is_loop_variable(self, node: ast.Name, tree: ast.AST) -> bool:
        """
        Check if a variable is used as a loop variable (acceptable to have short names).
        """
        for parent_node in ast.walk(tree):
            if isinstance(parent_node, (ast.For, ast.While)):
                # Check if the variable is the target of a for loop
                if isinstance(parent_node, ast.For):
                    if isinstance(parent_node.target, ast.Name) and parent_node.target.id == node.id:
                        return True
                    # Handle tuple unpacking in for loops
                    elif isinstance(parent_node.target, ast.Tuple):
                        for elt in parent_node.target.elts:
                            if isinstance(elt, ast.Name) and elt.id == node.id:
                                return True
        return False

    def _is_inside_function(self, node: ast.Call, tree: ast.AST) -> bool:
        """
        Check if a node is inside a function definition.
        """
        # This is a simplified check - a full implementation would need to track parent nodes
        for n in ast.walk(tree):
            if isinstance(n, ast.FunctionDef):
                if node.lineno >= n.lineno and node.lineno <= self._get_last_lineno(n):
                    return True
        return False

    def _get_last_lineno(self, node: ast.AST) -> int:
        """
        Get the last line number of a node.
        """
        max_lineno = getattr(node, 'lineno', 0)
        for child in ast.walk(node):
            if hasattr(child, 'lineno') and child.lineno > max_lineno:
                max_lineno = child.lineno
        return max_lineno

    def _generate_corrected_code(self, original_code: str) -> str:
        """
        Generate a corrected version of the code based on identified issues.

        Args:
            original_code: The original code

        Returns:
            A potentially corrected version of the code
        """
        lines = original_code.split('\n')
        corrected_lines = lines[:]

        # Apply fixes based on identified errors
        for error in self.errors:
            line_num = error.get('line', 0)
            if line_num > 0 and line_num <= len(corrected_lines):
                line_idx = line_num - 1
                original_line = corrected_lines[line_idx]

                # Fix assignment in if/while conditions
                if 'Assignment (=) used instead of comparison (==)' in error['message']:
                    # Replace single = with == in the condition
                    corrected_line = re.sub(r'(\w+)\s*=\s*(\w+)', r'\1 == \2', original_line)
                    if corrected_line != original_line:
                        corrected_lines[line_idx] = corrected_line

                # Fix typos of True/False
                if 'Possible typo' in error['message'] and 'true' in error['message'].lower():
                    corrected_line = re.sub(r'\btrue\b', 'True', original_line, flags=re.IGNORECASE)
                    if corrected_line != original_line:
                        corrected_lines[line_idx] = corrected_line
                elif 'Possible typo' in error['message'] and 'false' in error['message'].lower():
                    corrected_line = re.sub(r'\bfalse\b', 'False', original_line, flags=re.IGNORECASE)
                    if corrected_line != original_line:
                        corrected_lines[line_idx] = corrected_line

        # Apply fixes based on best practices
        for practice in self.best_practices:
            line_num = practice.get('line', 0)
            if line_num > 0 and line_num <= len(corrected_lines):
                line_idx = line_num - 1
                original_line = corrected_lines[line_idx]

                # Add pass statement to empty function if it has no body
                if 'should have a docstring' in practice['message']:
                    # Add a basic docstring to the function
                    func_name = practice['message'].split("'")[1]
                    # This is a simplified approach - in a real implementation, we'd need to be more careful
                    pass

        return '\n'.join(corrected_lines)


def format_results(results: Dict[str, Any]) -> str:
    """
    Format the analysis results for display.

    Args:
        results: The results from the code analysis

    Returns:
        A formatted string with the analysis results
    """
    output = []

    if results['errors']:
        output.append("❌ ERRORS FOUND:")
        for error in results['errors']:
            output.append(f"  Line {error.get('line', 'N/A')} - {error['type']}: {error['message']}")
            if 'explanation' in error:
                output.append(f"    Explanation: {error['explanation']}")
            output.append("")

    if results['warnings']:
        output.append("⚠️  WARNINGS:")
        for warning in results['warnings']:
            output.append(f"  Line {warning.get('line', 'N/A')} - {warning['type']}: {warning['message']}")
            if 'explanation' in warning:
                output.append(f"    Explanation: {warning['explanation']}")
            output.append("")

    if results['best_practices']:
        output.append("💡 BEST PRACTICES:")
        for practice in results['best_practices']:
            output.append(f"  Line {practice.get('line', 'N/A')} - {practice['type']}: {practice['message']}")
            if 'tip' in practice:
                output.append(f"    Tip: {practice['tip']}")
            output.append("")

    if not results['errors'] and not results['warnings'] and not results['best_practices']:
        output.append("✅ No issues found! Your code looks good!")

    output.append("\n📝 CORRECTED CODE:")
    output.append("```python")
    output.append(results['corrected_code'])
    output.append("```")

    return "\n".join(output)


def main():
    """
    Main function to run the code analyzer.
    """
    import argparse

    parser = argparse.ArgumentParser(description='Python Code Analyzer Tool')
    parser.add_argument('file', nargs='?', help='Python file to analyze')
    parser.add_argument('-i', '--interactive', action='store_true',
                        help='Run in interactive mode')

    args = parser.parse_args()

    if args.interactive or not args.file:
        if args.file:
            # If a file was provided but we're in interactive mode, read the file
            with open(args.file, 'r') as file:
                code = file.read()
            print(f"Analyzing code from {args.file}:\n")
        else:
            # Read code from stdin
            print("Enter your Python code (press Ctrl+D or Ctrl+Z when done):")
            code = sys.stdin.read()
            print("\nAnalyzing your code:\n")
    else:
        # Read code from specified file
        try:
            with open(args.file, 'r') as file:
                code = file.read()
            print(f"Analyzing code from {args.file}:\n")
        except FileNotFoundError:
            print(f"Error: File '{args.file}' not found.")
            return
        except Exception as e:
            print(f"Error reading file: {e}")
            return

    if not code.strip():
        print("No code provided!")
        return

    analyzer = CodeAnalyzer()
    results = analyzer.analyze_code(code)

    print(format_results(results))

    # If there are errors, exit with non-zero code
    if results['errors']:
        sys.exit(1)


if __name__ == "__main__":
    main()