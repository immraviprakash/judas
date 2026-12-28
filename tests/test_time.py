from voice import spoken_time
cases = {"It's 12:08 PM.":"It's twelve eight P M.", "1:01 AM":"one one A M",
         "12:00 PM":"twelve P M", "12:00 AM":"twelve A M", "09:05 am":"nine five A M",
         "3:10 PM":"three ten P M","7:20 PM":"seven twenty P M", "11:59 PM":"eleven fifty nine P M",
         "00:08:23":"00:08:23","08":"08","12:61 PM":"12:61 PM"}
for text,want in cases.items():
    assert spoken_time(text)==want, (text,spoken_time(text))
