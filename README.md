# QuotaSleep
A simple Python Sleep Library to create a quota for sleep functions to avoid looped sleep actions from eating too much time. 

## Why?
This is mostly for personal use, but the actual library is general use and fully open source. The standard use case is creating a library of functions to make sure any sleeps that are looped instead have a fall off or a cap (sleep(50) gradually becoming sleep(5) when trying to run the same function in a loop to reduce the amount of time lost to sleeping). 

```
#Target sleep time in seconds
target: float = 15.0,
#The budget of time you can spend sleeping
cap: float = 50.0,
#Minimum sleep time, default 0
minimum: float = 0.0,
# Repo -> Repo where sleep calls are stored, default is just the callstack encoded. 
repo: str = "",
# Timeframe -> The length of time to look back in the repo
timeframe: float = 86400.0,
# Filename -> the name of the repo/filename to store the sqlite db
filename = "sleep.db",
# Digit that you round the sleep times to.
num_digits = 2,
# At what point do you start cutting off the sleep. If your sleep cap budget is large and shared accross multiple systems you can set this to be 
gradient = .75

once you exceed 75% the next 25% start a fall off to the minimum, if your cap is 1,000,000 and you have 750,000 and want to sleep 10,000 with a min of 1, instead you will sleep 10,000 * (250,000 - 10,000) / 250,000  or  9600. 9600 is reported to the server, not 10,000.
```


```
"""Example Use Case"""

from quotasleep import Qsleep

# Sleep for 5 seconds with a budget of 15 seconds every 30 seconds
# This should run in about 15 seconds
sleep2 = Qsleep(target=5, cap=15, timeframe=30)
for i in range(0, 100):
    sleep2.sleep()
```