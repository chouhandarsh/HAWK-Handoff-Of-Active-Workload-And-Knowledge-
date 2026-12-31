# HAWK against CoLA on held-out drone images

CoLA temperature chosen on development images: 0.5 {'5.0': 18.42571138114553, '2.0': 18.60834072966998, '1.0': 18.94636884729856, '0.5': 19.544470523363483}

Positive = HAWK is better. AP points [95% interval].

cola5: clean +0.64 [+0.30, +0.80]; fog_3 +3.58 [+2.30, +4.04]; snow_3 +0.54 [-0.04, +0.80]; frost_3 +0.74 [+0.38, +1.09]; motion_blur_3 +0.80 [+0.50, +1.14]; contrast_3 +4.18 [+3.13, +5.63]; brightness_3 +0.03 [-0.12, +0.24]; mean +1.50 [+1.29, +1.70]

colaT: clean +0.04 [-0.01, +0.06]; fog_3 +0.03 [-0.03, +0.05]; snow_3 -0.00 [-0.01, +0.01]; frost_3 +0.00 [-0.00, +0.03]; motion_blur_3 -0.00 [-0.01, +0.00]; contrast_3 -0.01 [-0.03, +0.05]; brightness_3 -0.01 [-0.05, +0.01]; mean +0.01 [-0.00, +0.01]

average: clean +0.89 [+0.51, +1.10]; fog_3 +4.81 [+3.29, +5.27]; snow_3 +1.00 [+0.40, +1.31]; frost_3 +0.94 [+0.52, +1.34]; motion_blur_3 +1.27 [+0.88, +1.72]; contrast_3 +5.68 [+4.33, +7.29]; brightness_3 +0.08 [-0.10, +0.30]; mean +2.09 [+1.80, +2.37]

Right knowledge withheld, mean gain over the source detector:

- HAWK picks nearest +2.39
- cola5 +0.98
- colaT +2.42
- average +0.79

Orders with both methods: [1729]

After replacement, AP at (0, 64, 256, 512) new images (HAWK / CoLA learned weights / cold start):

- fog_3: 20.31 20.03 20.19 20.40 / 14.44 20.17 20.22 20.40 / 11.60 12.45 16.33 20.29
- frost_3: 12.92 12.85 12.99 13.56 / 11.55 12.83 13.01 13.52 / 11.11 11.22 11.71 12.30
- motion_blur_3: 9.17 9.14 9.19 9.39 / 7.09 8.12 9.20 9.45 / 7.21 7.67 8.65 9.05
- contrast_3: 19.30 19.38 19.19 19.47 / 12.41 19.24 18.89 19.59 / 8.42 9.37 14.63 18.81
