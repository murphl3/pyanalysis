from ast import AST

def retrieve(filepath: str | None = None) -> (str, AST):
	from ast import parse, unparse, Module, Assign, FunctionDef
	source: str = ''
	source_tree: AST
	if filepath is None:
		try:
			with open(__file__, 'r') as sourcefile:
				source = sourcefile.read()
				source_tree = parse(source)
		except:
			from types import FrameType, FunctionType, ModuleType, BuiltinFunctionType
			from inspect import currentframe, getsource, getsourcefile
			from subprocess import Popen, check_output, PIPE
			from tempfile import mkstemp
			from sys import executable
			from os import write, remove
			frame: FrameType = currentframe()
			if frame is None:
				raise Exception('The caller of \'analyze()\' could not be identified.')
			frame = frame.f_back
			default_globals: set[str] = set(check_output([executable, '-c', 'from inspect import currentframe; print(\',\'.join(currentframe().f_globals.keys()), end = None)'], text = True).split(','))
			(fd, file) = mkstemp(suffix = '.py')
			write(fd, 'from inspect import currentframe; print(\',\'.join(currentframe().f_globals.keys()), end = None)'.encode())
			del fd
			execution_error: bool = False
			try:
				default_globals = default_globals.union(set(check_output([executable, file], text = True).split(',')))
			except:
				execution_error = True
			finally:
				remove(file)
			if execution_error:
				raise Exception('The default globals of this executable could not be identified.')
			del file
			del execution_error
			proc = Popen([executable, '-quiB'], stdin = PIPE, stdout = PIPE, stderr = PIPE, text = True)
			proc.stdin.write('from inspect import currentframe; print(\',\'.join(currentframe().f_globals.keys()), end = None)')
			from subprocess import signal
			proc.stdin.close()
			default_globals = default_globals.union(set(proc.stdout.readlines()[-1].rstrip().split(',')))
			del proc
			source_globals = list(filter(lambda item: item[0] not in default_globals and item[0][:2] + item[0][-2:] != '____', frame.f_globals.items()))
			source_tree = Module()
			for key, value in source_globals:
				if isinstance(value, ModuleType):
					# TODO: Ensure correct import path.
					if value.__name__ == key:
						source_tree.body.append(parse(f'import {key}').body[0])
					else:
						source_tree.body.append(parse(f'import {value.__name__} as {key}').body[0])
				elif isinstance(value, FunctionType):
					if value.__module__ == '__main__':
						source_tree.body.append(parse(getsource(value)).body[0])
					# TODO: Ensure correct import path.
					else:
						if value.__name__ == key:
							source_tree.body.append(parse(f'from {value.__module__} import {key}').body[0])
						else:
							source_tree.body.append(parse(f'from {value.__module__} import {value.__name__} as {key}').body[0])
				else:
					if value.__module__ == '__main__':
						source_tree.body.append(parse(f'{key} = {value}').body[0])
					# TODO: Ensure correct import path.
					else:
						if value.__name__ == key:
							source_tree.body.append(parse(f'from {value.__module__} import {key}').body[0])
						else:
							source_tree.body.append(parse(f'from {value.__module__} import {value.__name__} as {key}').body[0])
			source = unparse(source_tree)
			if any(map(lambda definition: isinstance(definition, FunctionDef) and definition.name == 'main', source_tree.body)):
				source_tree.body.append(parse('if __name__ == \'__main__\':\n\tmain()').body[0])
	else:
		with open(filepath, 'r') as sourcefile:
			source = sourcefile.read()
			source_tree = parse(source)
	return (source, source_tree)

def check(filepath: str | None = None) -> bool:
	from ast import Module, Assign, FunctionDef, If, Expr, unparse
	from sys import stderr
	output: bool = True
	analysis: str = ''
	try:
		(source, source_tree) =  retrieve(filepath)
	except error as Exception:
		print('The source code could not be compiled.', file = stderr)
		print('Please check for extra characters in the code that should be commented out or removed.', file = stderr)
		print('Specific error:', file = stderr)
		raise error
	if not any(map(lambda definition: isinstance(definition, FunctionDef) and definition.name == 'main', source_tree.body)):
		analysis += 'This code does not have a main function.\n'
		output = False
	if not any(map(lambda definition: isinstance(definition, Expr) and definition.body[0].value.func.id == 'main', source_tree.body)) and not any(map(lambda definition: isinstance(definition, If) and unparse(definition.test) == '__name__ == \'__main__\'' and any(map(lambda inner_definition: isinstance(inner_definition, Expr) and inner_definition.value.func.id == 'main', definition.body)), source_tree.body)):
		analysis += 'This code does not call its main function.\n'
		output = False
	try:
		from requirements import analyze
		external_analysis, external_result = analyze(source, source_tree)
		analysis += external_analysis
		output &= external_result
	except ImportError as error:
		pass
	except error as Exception:
		pass
	finally:
		print(analysis.rstrip(), file = stderr)
	return output

def export(filepath: str, sourcepath: str | None = None, override: bool = False) -> bool:
	from os.path import realpath, exists
	try:
		(source, source_tree) =  retrieve(sourcepath)
	except error as Exception:
		raise error
	if exists(realpath(filepath)) and not override:
		while True:
			current_input = input(f'Are you sure you want to overwrite \'{filepath}\'? (Y/N): ').lower()
			if current_input in ['y', 'yes']:
				break
			elif current_input in ['n', 'no']:
				return False
			else:
				print(f'\'{current_input}\' is not a valid response.')
	output: bool = True
	with open(realpath(filepath), 'w') as out_file:
		try:
			out_file.write(source)
		except:
			output = False
	return output

if __name__ == '__main__':
	check()