def f1(a1,a2):
	return a1+a2

def f2(a1,a2):
	return a1 * a2

def f3(a1,a2):
	if a2 == 0:
		raise ZeroDivisionError("cannot divide by zero")
	return a1 / a2
