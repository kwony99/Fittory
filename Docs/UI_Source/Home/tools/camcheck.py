import numpy as np, math, sys
exec(open('camfit.py').read().split("pairs=")[0])
cams={'v7':[-80,-120,200,-6,-3,75],'fitWL':[-80.3,193.9,221.1,-15,-6.1,80.2],'mid':[-120,60,215,-10,-5,80],'mid2':[-160,0,215,-8,-4.5,78]}
pts={'conv L top':(850,-514,66),'conv R top':(850,594,66),'catwalk L':(880,-500,330),'catwalk R':(880,590,330),'lamp1':(868,-96,208),'lamp2':(868,250,208),
     'win TL':(490,-560,357),'win TR':(810,-560,357),'win BL':(490,-560,195),'win BR':(810,-560,195),'cab bot':(572,-545,0),'cab top':(572,-545,152),
     'floor back L':(900,-560,0),'floor back R':(900,590,0)}
for k,c in cams.items():
    print(k, c)
    for n,P in pts.items():
        print('   %-14s'%n, np.round(proj(c,P)))
