"""Reusable residential bays and furnishings. All work in local coordinates.

The two published renovation floor plans establish the bay and wet-room
layout. The bed frames, cabinet details, books and fabrics are interpretations
of the mixed-building photo sets, not inventories of occupied rooms.
"""
from math import pi
from shapely.geometry import Polygon

import craft
from .core import LIBRARY,shift,solid,panel,passage,rail,pipe
from .dorm_plan import FIVE,EIGHT


def loft(l,var):
    """One two-metre loft with a desk, wardrobe, rail, stool and ladder.
    +X points into the room, and the ladder is at the +Y end."""
    cloth,blanket=[('linen','aqua'),('milk','fabric'),('fabricgrey','inkblue'),
                   ('creamfloor','coralbud')][var%4]
    steel='galv' if var%2 else 'acwhite'
    for x in (-.438,.438):
        for y in (-.987,.987):
            l.block(x,y,.047,.048,0,2.055,steel)
            l.block(x,y,.057,.057,0,.045,'graphite')
        l.block(x,0,.043,2.02,1.708,1.806,steel)
        l.block(x,0,.034,2.03,2.012,2.05,steel)
    # Mattress, cushion and folded blanket.
    l.block(0,0,.852,1.963,1.745,1.797,'woodfloor')
    l.block(0,0,.871,1.959,1.799,1.886,cloth)
    l.block(0,-.734,.647,.38,1.886,1.987,'milk')
    for j in range(3):
        l.block(.034,.578,.698,.593,1.887+j*.048,1.931+j*.048,blanket)
    for j in range(7):
        l.block(.44,-.84+j*.226,.023,.023,1.783,2.084,steel)
    l.block(.44,-.167,.042,1.647,2.051,2.094,steel)
    for y in (-.99,.99):
        for z in (1.876,2.04):l.block(0,y,.873,.03,z,z+.031,steel)
    # Under-bed cabinet. Keep the centre of the bay clear for a chair.
    l.block(-.104,-.666,.61,.6,.03,1.705,'bookcase')
    for y in (-.807,-.522):
        l.block(.205,y,.025,.276,.087,1.69,'laminate')
        l.block(.23,(y-.665)*.39-.665,.035,.024,.63,.84,'inox')
    l.block(-.164,.31,.58,1.309,.739,.787,'paleoak')
    l.block(-.435,.315,.021,1.285,.207,1.695,'laminate')
    l.block(-.217,.788,.477,.316,.047,.738,'bookcase')
    for z in (.093,.3,.505):
        l.block(.031,.792,.033,.29,z,z+.189,'laminate')
        l.block(.053,.792,.018,.113,z+.112,z+.131,'inox')
    for z in (1.306,1.634):l.block(-.321,.316,.267,1.315,z,z+.035,'bookcase')
    for i in range(4+var%4):
        y=-.203+.058*i
        l.block(-.302,y,.177,.052,1.342,1.558+.021*((var+i)%4),
                ['inkblue','milk','seatback','aqua','fabricgrey'][(i+var)%5])
        l.block(-.211,y,.012,.035,1.392,1.426,'ivory')
    l.block(-.271,.632,.169,.236,1.345,1.585,'foyer')
    l.block(-.139,.421,.216,.307,.788,.808,'milk')
    if var%2:
        l.block(-.312,.067,.037,.412,.85,1.118,'frameblack')
        l.block(-.288,.067,.011,.389,.868,1.099,'nightglass')
        l.block(-.334,.067,.036,.034,.77,.936,'frameblack')
        l.block(-.291,.067,.139,.176,.787,.798,'graphite')
        l.block(-.038,.067,.135,.348,.789,.808,'graphite')
    else:
        l.block(-.28,.456,.121,.106,.784,.807,'aqua')
        l.beam((-.28,.456,.799),(-.208,.456,1.122),.017,'inox')
        l.block(-.114,.456,.223,.075,1.115,1.144,'aqua')
        l.block(-.114,.456,.192,.053,1.104,1.116,'lampgold')
    for x in (.047,.365):
        for y in (-.013,.306):l.block(x,y,.032,.032,0,.456,'walnut')
    l.block(.208,.146,.382,.382,.435,.475,'oak')
    if var%3:
        for y in (-.013,.306):l.block(.366,y,.031,.036,.457,.839,'walnut')
        l.block(.366,.146,.045,.372,.712,.845,'oak')
    for y in (.571,.943):
        l.beam((.643,y,0),(.471,y,1.812),.035,steel)
    for j in range(6):
        h=.254+.274*j
        l.block(.643-h*.095,.757,.075,.402,h-.031,h,steel)


def cubicle(l,w,s):
    """Partition + side door, tiled floor, shower, basin and mirror."""
    x=-s*(w*.25-.021)
    l.block(x,2.107,w*.5-.174,1.819,.002,.019,'paver')
    for y in (1.175,3.123):l.block(x,y,w*.5-.055,.12,0,2.737,'roomwall')
    side=shift(l,-s*.014,2.106,pi/2)
    panel(side,-.95,.95,0,0,2.737,'roomwall',[(.11,.762,0,2.073)],depth=.123)
    passage(side,.11,0,0,.762,2.073,depth=.12,leaf='greychair',opened=False)
    l.block(x,1.281,.572,.068,.906,1.713,'pewter')
    l.block(x,1.317,.537,.025,.932,1.696,'dayglass')
    l.block(x,1.512,.637,.364,.16,.773,'alcove')
    l.block(x,1.514,.662,.412,.769,.84,'milk')
    l.block(x,1.526,.51,.253,.839,.85,'paver')
    pipe(l,[(x,1.35,.829),(x,1.35,1.009),(x,1.489,1.009)],.018,'inox',6)
    l.block(x,2.522,.418,.68,.019,.07,'milk')
    l.block(x,2.53,.283,.479,.065,.071,'greychair')
    pipe(l,[(x,3.038,.84),(x,3.038,2.262),(x,2.785,2.262)],.02,'inox',6)
    l.block(x,2.781,.187,.181,2.211,2.254,'inox')


def bay(l,variant):
    number,hand=variant
    plan=FIVE if number==5 else EIGHT
    w,d,h=plan.width,plan.depth,plan.rise-.156
    # Paired half walls meet on the grid. Each opening has a true reveal.
    for s in (-1,1):
        l.block(s*(w/2-.06),(d+1.05)/2,.12,d-1.05,0,h,'roomwall')
        l.block(s*(w/2-.07),(d+3.27)/2,.145,d-3.29,.002,.108,'alcove')
        l.block(s*(w/2-.054),d+.76,.106,1.534,-.036,h,'ivory')
    x=hand*.238*w
    panel(l,-w/2,w/2,1.05,0,h,'roomwall',
          [(x,1.006,0,2.406),(-x,.86,1.957,2.461)],depth=.18)
    craft.sash(l,-x,1.068,1.93,.883,.544,2,1,trim='acwhite',pane='iceglass')
    passage(l,x,1.05,0,1.006,2.18,leaf=None)
    craft.sash(l,x,1.043,2.146,1.015,.304,2,1,trim='walnut',pane='iceglass')
    l.block(x-hand*.443,1.567,.058,.831,.02,2.106,'oak')
    l.block(x-hand*.443,1.568,.065,.713,.153,1.54,'laminate')
    l.block(x-hand*.443,1.93,.119,.031,.88,.971,'inox')
    l.block(x+.01,.943,.329,.024,2.46,2.61,'fabric')
    l.block(x+.01,.928,.192,.011,2.506,2.553,'ivory')
    cubicle(l,w,hand)
    # Door to the open balcony, with separate window and transom.
    holes=[(.591,.92,0,2.48),(-.588,1.402,.849,2.48)]
    panel(l,-w/2,w/2,d,0,h,'creambrick',holes,depth=.233)
    craft.sash(l,-.588,d,.837,1.42,1.658,2,1,trim='acwhite',pane='sheetglass')
    craft.sash(l,.591,d,2.082,.933,.406,1,1,trim='acwhite',pane='sheetglass')
    passage(l,.591,d,0,.92,2.137,.235,leaf=None)
    l.block(1.04,d+.455,.045,.765,.024,2.053,'acwhite')
    l.block(1.04,d+.451,.052,.649,.709,1.977,'sheetglass')
    l.block(-.586,d-.121,1.566,.398,.781,.855,'ivory')
    l.block(0,d-.131,2.967,.15,2.496,2.615,'pewter')
    for j in [-1,1]:
        l.block(j*1.336,d-.163,.23,.109,.364,2.52,'linen')
    # Slab edge breaks outward in the middle of each bay at Five.
    if plan.five:
        outline=[(-w/2,d-.11),(w/2,d-.11),(w/2,d+1.51),(.782,d+1.51),
                 (.227,d+2.01),(-.227,d+2.01),(-.782,d+1.51),(-w/2,d+1.51)]
    else:outline=[(-w/2,d-.11),(w/2,d-.11),(w/2,d+1.51),(-w/2,d+1.51)]
    solid(l,Polygon(outline),-.18,-.023,'base','paver')
    for (a,b),(x,y) in zip(outline[2:-1],outline[3:]):
        l.beam((a,b,.284),(x,y,.284),.144,'ivory',.682)
        l.beam((a,b,.64),(x,y,.64),.173,'pewter',.071)
        for z in (.768,.929,1.096):l.beam((a,b,z),(x,y,z),.04,'galv')
        l.block(a,b,.063,.063,.59,1.113,'galv')
    for dx in (-1.27,0,1.27):
        if not dx and plan.five:continue
        l.block(dx,d+1.51,.043,.043,.6,1.1,'galv')
    for s in (-1,1):
        l.block(s*1.227,d+1.008,.037,.04,2.24,h,'galv')
    l.block(0,d+1.008,2.49,.037,2.225,2.255,'galv')
    if hand>0:
        pipe(l,[(-w*.5+.239,d+.317,-.05),(-w*.5+.239,d+.317,h+.158)],.054,'acwhite',8)
    l.block(0,d+1.46,w,.147,-.21,-.05,'brickblue' if plan.five else 'pewter')


def beds(l,variant):
    number,style=variant
    plan=FIVE if number==5 else EIGHT
    x=plan.width/2-.614
    for side in (-1,1):
        y=(3.179+plan.depth-.122)/2
        for j in (-1,1):
            loft(shift(l,-side*x,y+j*1.026,0 if side==1 else pi),
                 (style+side+j*2+(j==side))%4)


LIBRARY.update(dormbay=('寝室开间、卫浴与阳台',bay),
               loftbeds=('四人间 · 床架与下桌组合',beds))
