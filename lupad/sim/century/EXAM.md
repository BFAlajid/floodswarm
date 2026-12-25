# The exam, written down before it was run

Written on 25 December 2026. Nobody has looked at how the planner does on the flood of Tino in these four towns, and no setting of 0.3 was chosen on them. Their streets are not new to the code: the safety tests flew made-up operations with made-up floods over them.

- **Towns:** Consolacion, Liloan, Mandaue and Cebu City. The practice towns were Talisay, Minglanilla, Naga and Compostela.
- **Flood:** the satellite map of 4 November 2025 (typhoon Tino), cut to 50 m street pieces, with that day's weather hour by hour.
- **Same storm, same satellite product as in practice.** So this tests new streets, hills, power lines and flood shapes. It does not test a new storm.
- **Drones:** four Matrice 30T, each with three battery pairs and one charging station. Cebu City has three times the streets of Talisay and gets twelve, the most that Lupad takes. Second fleet: half Matrice 30T, half Mini 4 Pro.
- **Rules:** reach 2 km with a permit, and written leave to fly inside the 10 km circle of Mactan airport. Without that leave most of these four towns is closed.
- **Luck:** the same as in practice. Contact between crews and command post 70% of the time, 2% of the flights lose the drone, live marks catch 90% of the water.
- **Runs:** 100 for each line, random numbers from 5001 on.
- **Clock:** starts at the first take-off, stops at night, and keeps running while wind or rain keeps the drones down by day.
- **Targets, unchanged since the first version:** half of the flooded streets known at the command post within 1 hour, 85 of 100 within 2 hours, 99 of 100 within 4 hours.
- **One run.** Whatever comes out goes into docs/TYPHOONS.md.

`python3 tables.py exam`

Fingerprints (md5) of what will be run:

- planner, core/lupad.c: b8e9205c0967c339e55e7445ae95cbc8
- replay program, core/century.c: a9d91dcf5cc106f9ac4f8272d13cd044
- built program, build/century (gcc -O3 -march=native, so it differs from machine to machine): 168879f17de91753244126a41a12892c
