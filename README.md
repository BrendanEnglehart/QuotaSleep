# QuotaSleep
A simple Python Sleep Library to create a quota for sleep functions to avoid looped sleep actions from eating too much time. 

## Why?
This is mostly for personal use, but the actual library is general use and fully open source. The standard use case is creating a library of functions to make sure any sleeps that are looped instead have a fall off or a cap (sleep(50) gradually becoming sleep(5) when trying to run the same function in a loop to reduce the amount of time lost to sleeping). 

The base use case. 
```
# Target -> Target sleep time in seconds, default 5
# Min -> Minimum sleep time, default 0
# Cap -> The most time you can spend sleeping, once you exceed 75% the next 25% start a fall off to the minimum, (if your cap is 1,000,000 and you have 750,000 and want to sleep 10,000 with a min of 1, instead you will sleep 10,000 * (250,000 - 10,000) / 250,000  or  9600. 9600 is reported to the server, not 10,000. default is 50. 
# Repo -> Repo where sleep calls are stored, default is just the callstack smushed together. 
# Timeframe -> The length of time to look back in the repo to 
def qsleep(self, target:float, cap:float, min:float, repo:str, timeframe:float):
```
