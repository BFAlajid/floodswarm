# First test on a real drone

Goal: find out whether a real controller accepts the file, whether the drone does what the map shows, whether the film lands on the right streets, and how much a person spots on the live picture. Half a day, one drone, two people, no flood.

Files like these already fly. HOT's DroneTM and YMapper write the same kind of file for the Mini 4 Pro, Air 3 and Mavic 3, and pilots use both. Lupad's own file has still never been on a real controller.

## Before

- A registered drone, its pilot, and leave from the owner of an open field at least 10 km from the airport, or the clearance. No houses under the route: flying over a populated area needs a special flight permit from CAAP.
- Daylight, no rain, wind under 20 km/h. HOT's own checklist grounds a Mini above that, and so does Lupad (5.7 m/s).
- Near the airport: in November 2025 DJI [turned its last no-fly zones into warnings](https://www.dji.com/media-center/announcements/dji-expands-geo-system-update-to-remaining). A drone or an app that has not been updated since may still refuse to start. Update both while there is internet.
- No power line, mast or wire over the field. Lupad knows only the big lines on OpenStreetMap.
- Lupad on every phone that will be used. Plan something, close the page, open it again. Is it still there? If a line on top says that the browser forgets your work, save a file after every flight.
- The set-up: reach 500 m, minutes a flight set to 8, one barangay ticked, camera on "Film all the way".
- A card reader that fits the phone, and two memory cards for the drone: one is watched while the other flies. DJI Pilot 2 needs one more for the flight file.
- DJI Fly only: the drone has flown at least one waypoint mission made in the app. Without that the folder for the file does not exist. DJI Fly has no import, so the file goes over a USB-C cable into a folder that newer Android phones hide. Do it once at home. HOT describes [two ways](https://docs.drone.hotosm.org/manuals/alternative-transfer/), from a computer and from a phone.
- In the camera settings turn on video subtitles, so that the drone writes an .SRT file next to the film. Clocks of both phones right.
- Ten blue tarps or sheets, or ten puddles that somebody noted down. They stand in for water. The person who marks must not know where they are.
- Write down the drone model, app and firmware version.

## Part 1: on the table, propellers off

1. Save the flight file and load it the way the Fly tab says.
2. Does the app open it without a complaint? If not, photograph the message and stop. That is the most useful result of the day.
3. Compare with Lupad: number of points, length, first height, start and end.
4. Set the return height and the low-battery level from the pilot's sheet. Camera: video, 1080p, H.264, 1x zoom, straight down.
5. Do not save the mission inside DJI Fly. It bends the straight legs.

## Part 2: over the field

1. Take off within 30 m of the pin. Every height in the file counts from there. "How far am I from the pin?" on the Fly tab asks the phone where it stands: pace the distance out and compare. One person flies and watches the drone. Take over at any surprise. Nobody touches the zoom or tilt wheel.
2. In DJI Fly press record, then start. In Pilot 2 the route should start the recording by itself: look for the red light.
3. Press "It took off" at the moment it leaves the ground. The second person watches the live picture and taps water on the phone.
4. Every few minutes compare the street on the phone with the controller. Wrong? Tap the square where the drone is. Count how often that was needed.
5. Does the drone fly through the bends, or does it stop at them? Note take-off time, landing time and battery left.
6. Where does the picture stutter or freeze? Note the square on the phone. Lupad keeps out of the shadow of hills. It knows nothing of trees and houses close by.
7. Put the battery on the charger in the car. How long until it is full? Lupad counts 42 minutes for a pair of a Matrice 30 and 58 for a battery of a Mini 4 Pro.

## Part 3: the film

1. Open the film in the Mark tab, first without the .SRT file. Does it jump to the right street? By how many seconds is it off?
2. The same with the .SRT file.
3. Play it back at four times the speed. Mark what was missed in the air.
4. Count the sheets: how many were tapped live, how many only on the film, how many never.
5. Second phone: swap codes, compare the Report tab. The numbers must match.

## Write down

| Question | Lupad said | Field |
|---|---|---|
| Did the app open the file? | yes | |
| Minutes to get the file onto the controller | | |
| Did Pilot 2 start and stop the recording? | yes | |
| Stops at the bends? | no | |
| Does the phone keep the work when the page is closed? | not a downloaded file on Android | |
| Does the screen stay on during the flight? | yes | |
| Distance from the pin, in metres | as the phone says | |
| Minutes in the air | | |
| Battery left | about 30% or more | |
| Minutes to charge | 42 (Matrice 30, a pair), 58 (Mini 4 Pro) | |
| Phone and controller on the same or the next street | 54 to 97 times in 100, 95 to 100 with a tap every five minutes | |
| Film without .SRT, seconds off | 11 at worst on a full flight, 16 on a short one | |
| Film with .SRT, seconds off | 1 at worst | |
| Sheets marked live, of ten | 9 | |
| Sheets found on the film | the rest | |
| Highest point above ground | under 120 m | |
| Seconds without a picture on the way | none | |

Send the file, the .SRT file, photos of any message and this table back into the project. `docs/TESTS.md` lists what is already proven in simulation.
