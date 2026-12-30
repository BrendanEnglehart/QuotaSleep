"""Example Use Case"""

from qsleep.quotesleep import Qsleep

sleep2 = Qsleep(target=5, cap=15, timeframe=30)
for i in range(0, 100):
    sleep2.sleep()
