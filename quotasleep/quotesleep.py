"""
# QuotaSleep
A simple Python Sleep Library to create a quota for sleep functions to avoid looped sleep actions
 from eating too much time.

## Why?
This is mostly for personal use, but the actual library is general use and fully open source. 
The standard use case is creating a library of functions to make sure any sleeps that are looped 
instead have a fall off or a cap (sleep(50) gradually becoming sleep(5) when trying to run the same
 function in a loop to reduce the amount of time lost to sleeping).

The base use case.
```
# Target -> Target sleep time in seconds, default 5
# Min -> Minimum sleep time, default 0
# Cap -> The most time you can spend sleeping,
#  once you exceed 75% the next 25% start a fall off to the minimum, 
# (if your cap is 1,000,000 and you have 750,000 and want to sleep 10,000 with a min of 1, 
# instead you will sleep 10,000 * (250,000 - 10,000) / 250,000  
# or  9600. 9600 is reported to the server, 
# not 10,000. default is 50.
# Repo -> Repo where sleep calls are stored, default is just the callstack smushed together.
# Timeframe -> The length of time to look back in the repo to
def qsleep(self, target:float, cap:float, min:float, repo:str, timeframe:float):
```
"""
from time import sleep
import traceback
import hashlib
import sqlite3


class Qsleep:
    """Sleep Quota, the alarm clock for sleep functions."""

    default_repo = ""
    default_target = 15.0
    default_cap = 500.0
    default_minimum = 0.0
    default_timeframe = 86400.0
    default_filename = "sleep.db"
    default_num_digits = "2"
    default_gradient = .75

    def __init__(
        self,
        target: float = 15.0,
        cap: float = 50.0,
        minimum: float = 0.0,
        repo: str = "",
        timeframe: float = 86400.0,
        filename = "sleep.db",
        num_digits = 2,
        gradient = .75
    ):
        # Target -> Target sleep time in seconds, default 5
        # Min -> Minimum sleep time, default 0
        # Cap -> The most time you can spend sleeping,
        #   once you exceed 75% the next 25% start a fall off to the minimum,
        #   (if your cap is 1,000,000 and you have 750,000 and want to sleep 10,000 with a min of 1,
        #   instead you will sleep 10,000 * (250,000 - 10,000) / 250,000  or  9600.
        #   9600 is reported to the server, not 10,000. default is 50.
        # Repo -> Repo where sleep calls are stored, default is just the callstack smushed together.
        # Timeframe -> The length of time to look back in the repo to
        self.default_target = target
        self.default_cap = cap
        self.default_minimum = minimum
        self.default_repo = repo
        self.default_timeframe = timeframe
        self.default_filename = filename
        self.default_num_digits = num_digits
        self.default_gradient = gradient
        if repo == "":
            self.default_repo = self.generate_repo_name()

    def defined_sleep(self, target, cap, minimum, repo, timeframe, filename):
        """Sleep for some time, this is the processing function"""
        sleep_time = self.get_sleep_time(repo, timeframe, filename)
        if sleep_time and sleep_time > cap:
            if minimum > 0:
                self.post_sleep_results(minimum, repo, filename)
                sleep(minimum)
            return
        if sleep_time and sleep_time + target > cap * self.default_gradient:
            value = max(minimum, round(target * ((cap - sleep_time) / (cap )), self.default_num_digits))
            if value > 0:
                self.post_sleep_results(value, repo, filename)
                sleep(value)
            return
        self.post_sleep_results(target, repo, filename)
        sleep(target)

    def db(self, db=None):
        """shorthand function to grab database info, interchangeable in case of shared repo"""
        if db is None:
            db = self.default_filename
        return sqlite3.connect(db)

    def post_sleep_results(self, sleep_time:float, repo=None, filename=None):
        """Post results to db"""
        with self.db(filename) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(f"""CREATE TABLE IF NOT EXISTS {repo} (
                value REAL,
                date INTEGER DEFAULT (unixepoch()) 
                );""")
            cursor.execute(f"INSERT INTO {repo} (value) VALUES (?);", (sleep_time, ))
            conn.commit()

    def get_sleep_time(self, repo=None, timeframe=None, filename=None):
        """Return Total Sleep time for timeframe"""
        if timeframe is None:
            timeframe = self.default_timeframe
        with self.db(filename) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(f"""CREATE TABLE IF NOT EXISTS {repo} (
                value REAL,
                date INTEGER DEFAULT (unixepoch()) 
                );""")
            cursor.execute(f"SELECT * from {repo} sleep_times \
                    WHERE sleep_times.date > unixepoch('now') - {timeframe};")
            cursor.execute(f"SELECT COALESCE(sum(value), 0)  as total_value from {repo} sleep_times \
                    WHERE sleep_times.date > unixepoch('now') - {timeframe};")
            for row in cursor.fetchall():
                return row["total_value"]

    def sleep(self, **kwargs):
        """Default function, normally just being called with qsleep.sleep(),
        but optionally qsleep.sleep(cap=something)"""
        if len(kwargs) == 0:
            return self.defined_sleep(
                self.default_target,
                self.default_cap,
                self.default_minimum,
                self.default_repo,
                self.default_timeframe,
                self.default_filename
            )
        else:
            options = {
                "target": self.default_target,
                "cap": self.default_cap,
                "minimum": self.default_minimum,
                "repo": self.default_repo,
                "timeframe": self.default_timeframe,
                "filename" : self.default_filename
            }
            for key, value in kwargs.items():
                if key in options:
                    options[key] = value
                return self.defined_sleep(**options)

    def generate_repo_name(self):
        """Generate a consistant repo name"""
        repo = ""
        for line in traceback.format_stack():
            repo += line.split()[-1]
        return hashlib.md5(repo.encode()).hexdigest()
