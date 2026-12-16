from calc import add,fx,upi

def test_add():
	assert add(10,20) == 30

def test_fx():
	assert fx(120)

def test_upi():
	assert upi('ab') == 'AB'