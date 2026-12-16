from app import f1,f2,f3

def test_f1():
	assert f1(10,20) == 30

def test_f2():
	assert f2(10,20) == 200

def test_f3():
	try:
		f3(10,0)
	except ZeroDivisionError:
		assert True