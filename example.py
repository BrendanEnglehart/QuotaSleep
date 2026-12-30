"""Example Use Case"""

from quotasleep import Qsleep

# Sleep for 5 seconds with a budget of 15 seconds every 30 seconds
# This should run in about 15 seconds
sleep2 = Qsleep(target=5, cap=15, timeframe=30)
for i in range(0, 100):
    sleep2.sleep()
