"""Hand-entered approximate coordinates (lat, lon) and venue altitudes (m). Public-knowledge approximations; speculative modeling only."""
CITY={"Los Angeles":(34.04,-118.27),"Inglewood":(33.96,-118.34),"Anaheim":(33.81,-117.88),"Boston":(42.37,-71.06),"Cleveland":(41.50,-81.69),"Tampa":(27.94,-82.45),
"Edmonton":(53.55,-113.50),"Dallas":(32.79,-96.81),"Raleigh":(35.80,-78.72),"Oklahoma City":(35.46,-97.52),"Denver":(39.75,-105.0),"Washington":(38.90,-77.02),
"Pittsburgh":(40.44,-79.99),"Toronto":(43.64,-79.38),"Sunrise":(26.16,-80.33),"Philadelphia":(39.90,-75.17),"St. Louis":(38.63,-90.20),"Milwaukee":(43.04,-87.92),
"New York":(40.75,-73.99),"Brooklyn":(40.68,-73.98),"Elmont":(40.71,-73.73),"Uniondale":(40.72,-73.59),"Newark":(40.73,-74.17),"Miami":(25.78,-80.19),"Houston":(29.75,-95.36),
"Nashville":(36.16,-86.78),"Minneapolis":(44.98,-93.28),"Saint Paul":(44.94,-93.10),"San Jose":(37.33,-121.90),"Indianapolis":(39.76,-86.16),"Winnipeg":(49.89,-97.14),
"Montreal":(45.50,-73.57),"Phoenix":(33.45,-112.07),"Glendale":(33.53,-112.26),"Tempe":(33.43,-111.93),"Salt Lake City":(40.77,-111.90),"Atlanta":(33.76,-84.40),
"Portland":(45.53,-122.67),"San Antonio":(29.43,-98.44),"Memphis":(35.14,-90.05),"New Orleans":(29.95,-90.08),"Chicago":(41.88,-87.67),"Ottawa":(45.30,-75.93),
"Columbus":(39.97,-83.01),"Calgary":(51.04,-114.05),"Sacramento":(38.58,-121.50),"Charlotte":(35.23,-80.84),"Detroit":(42.34,-83.06),"Auburn Hills":(42.70,-83.25),
"Vancouver":(49.28,-123.11),"Orlando":(28.54,-81.38),"Lake Buena Vista":(28.37,-81.55),"Buffalo":(42.88,-78.88),"Las Vegas":(36.10,-115.18),"San Francisco":(37.77,-122.39),
"Oakland":(37.75,-122.20),"Seattle":(47.62,-122.35),"Austin":(30.27,-97.74),"Mexico City":(19.40,-99.10),"Stockholm":(59.33,18.07),"London":(51.50,-0.12),"Paris":(48.86,2.35),
"Kansas City":(39.10,-94.58),"Hartford":(41.76,-72.68),"Quebec City":(46.81,-71.21),"Lincoln":(40.82,-96.70),"Seattle ":(47.62,-122.35),"Prague":(50.08,14.44),"Helsinki":(60.17,24.94),
"Gothenburg":(57.71,11.97),"Tampere":(61.50,23.76),"Berlin":(52.52,13.40)}
STATE={"AL":(32.8,-86.8),"AK":(61.2,-149.9),"AZ":(33.4,-111.9),"AR":(34.8,-92.3),"CA":(36.0,-119.5),"CO":(39.6,-105.3),"CT":(41.6,-72.7),"DE":(39.0,-75.5),"DC":(38.9,-77.0),
"FL":(28.1,-81.7),"GA":(33.2,-83.6),"HI":(21.3,-157.8),"ID":(43.6,-116.2),"IL":(40.6,-88.6),"IN":(39.9,-86.3),"IA":(42.0,-93.2),"KS":(38.5,-97.0),"KY":(37.7,-85.0),
"LA":(30.9,-91.9),"ME":(44.7,-69.4),"MD":(39.0,-76.8),"MA":(42.3,-71.5),"MI":(43.0,-84.5),"MN":(45.0,-93.5),"MS":(32.7,-89.7),"MO":(38.5,-92.3),"MT":(46.9,-110.4),
"NE":(41.1,-97.0),"NV":(37.5,-116.5),"NH":(43.5,-71.6),"NJ":(40.3,-74.5),"NM":(34.8,-106.2),"NY":(41.8,-74.9),"NC":(35.6,-79.4),"ND":(47.5,-99.8),"OH":(40.4,-82.8),
"OK":(35.6,-97.0),"OR":(44.6,-122.6),"PA":(40.6,-77.2),"RI":(41.7,-71.5),"SC":(33.9,-80.9),"SD":(44.3,-99.4),"TN":(35.9,-86.4),"TX":(31.1,-97.6),"UT":(40.2,-111.8),
"VT":(44.0,-72.7),"VA":(37.8,-78.2),"WA":(47.4,-121.5),"WV":(38.5,-80.9),"WI":(44.3,-89.6),"WY":(42.8,-107.3),"Bahamas":(25.05,-77.35),"Virgin Islands":(18.34,-64.9),
"Mexico":(20.6,-87.1),"Cayman Islands":(19.3,-81.4),"Jamaica":(18.1,-77.3),"PQ":(45.5,-73.6),"QC":(45.5,-73.6),"Puerto Rico":(18.4,-66.1),"Northern Ireland":(54.6,-5.9),
"NB":(45.9,-66.6),"AB":(51.0,-114.0),"England":(51.5,-0.1),"BC":(49.3,-123.1),"China":(31.2,121.5),"ON":(43.7,-79.4),"Ireland":(53.3,-6.3),"Italy":(41.9,12.5),"Germany":(52.5,13.4),"MB":(49.9,-97.1)}
ALT={"Denver":1609,"Salt Lake City":1288,"Boulder":1655,"Laramie":2184,"Colorado Springs":1839,"USAF Academy":2200,"Air Force Academy":2200,"Albuquerque":1619,"Provo":1387,"Logan":1382,
"Flagstaff":2106,"Reno":1373,"Fort Collins":1525,"Greeley":1430,"Ogden":1310,"Pocatello":1360,"Boise":824,"Bozeman":1461,"Missoula":978,"El Paso":1140,"Las Cruces":1191,
"Cedar City":1780,"St. George":860,"Las Vegas":610,"Lubbock":992,"Mexico City":2240,"Calgary":1045,"Edmonton":645,"Phoenix":331,"Tempe":331,"Glendale":331,"Spokane":562,"Cheney":720,"Ogden ":1310}
