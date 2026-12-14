import bpy
import bmesh
import math
import os
import json
from mathutils import Vector, Matrix
from math import sin, cos, pi

OUT = r'C:\Users\syntex\Desktop\сайт паш\Suzuki_Lets_II'
os.makedirs(OUT, exist_ok=True)
assert 'Suzuki Lets II | Studio' not in bpy.data.scenes, 'Model scene already exists; do not overwrite it.'
source_scene = bpy.context.scene
scene = bpy.data.scenes.new('Suzuki Lets II | Studio')
bpy.context.window.scene = scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 1
model = bpy.data.collections.new('LETS_II | MODEL')
scene.collection.children.link(model)
studio = bpy.data.collections.new('STUDIO | presentation only')
scene.collection.children.link(studio)
groups = {}
for name in ['01 | Bodywork', '02 | Wheels and forks', '03 | Seat and floor', '04 | Cockpit and mirrors', '05 | Lights', '06 | Exterior mechanical', '07 | Graphics and hardware']:
    c = bpy.data.collections.new(name)
    model.children.link(c)
    groups[name[:2]] = c
root = bpy.data.objects.new('Suzuki Lets II | 50cc | exterior', None)
model.objects.link(root)
root['reference'] = 'Blue Suzuki Lets II, two supplied photographs'
root['scope'] = 'Exterior visual model. No hidden internals. Unbaked procedural materials.'
root['dimensions_note'] = 'Reference-proportioned, not an engineering drawing.'


def material(name, color, metal=0, rough=.4, noise=0, scale=200, coat=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    n, links = m.node_tree.nodes, m.node_tree.links
    p = n.get('Principled BSDF')
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Metallic'].default_value = metal
    p.inputs['Roughness'].default_value = rough
    p.inputs['Coat Weight'].default_value = coat
    p.inputs['Coat Roughness'].default_value = .19
    if noise:
        tc = n.new('ShaderNodeTexCoord')
        tex = n.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value = scale
        tex.inputs['Detail'].default_value = 2
        bump = n.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = noise
        bump.inputs['Distance'].default_value = .001
        links.new(tc.outputs['Object'], tex.inputs['Vector'])
        links.new(tex.outputs['Fac'], bump.inputs['Height'])
        links.new(bump.outputs['Normal'], p.inputs['Normal'])
        ramp = n.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color = (*(v * .78 for v in color), 1)
        ramp.color_ramp.elements[1].color = (*(min(v * 1.15, 1) for v in color), 1)
        links.new(tex.outputs['Fac'], ramp.inputs[0])
        links.new(ramp.outputs[0], p.inputs['Base Color'])
        tc.location, tex.location, bump.location, ramp.location = (-700, 0), (-480, 0), (-220, -150), (-220, 100)
    return m


blue = material('01 | Suzuki deep sapphire metallic / clearcoat', (.008, .050, .155), .72, .235, .045, 1450, .65)
graphite = material('02 | Molded graphite ABS / fine grain', (.055, .061, .069), .05, .43, .18, 320)
black = material('03 | Satin black ABS', (.012, .016, .021), .05, .34, .08, 380)
rubber = material('04 | Tire rubber / micro pores', (.014, .017, .019), 0, .66, .30, 680)
groove = material('05 | Deep rubber grooves', (.004, .005, .006), 0, .83)
leather = material('06 | Black vinyl saddle / pebbled grain', (.019, .022, .027), 0, .46, .42, 720, .1)
stitch = material('07 | Saddle piping and stitching', (.073, .077, .085), 0, .63)
alloy = material('08 | Cast silver alloy', (.58, .63, .68), .82, .27, .055, 850)
chrome = material('09 | Polished aluminum / chrome', (.72, .77, .83), .95, .16)
steel = material('10 | Dark steel and fasteners', (.10, .12, .14), .8, .31)
engine = material('11 | Dark cast exterior covers', (.043, .047, .054), .32, .49, .19, 380)
cream = material('12 | Decal warm pearl', (.94, .92, .78), .23, .28)
gold = material('13 | Decal bronze gold', (.65, .29, .055), .68, .29)
red = material('14 | Ruby prismatic tail lens', (.38, .004, .009), .19, .19, .15, 900, .6)
amber = material('15 | Amber prismatic indicator lens', (1, .21, .008), .15, .2, .12, 850, .5)
lens = material('16 | Ribbed clear headlight acrylic', (.69, .78, .83), .38, .15, .07, 1100, .55)
glass = material('17 | Instrument glass', (.012, .027, .038), .35, .17, 0, 1, .6)
mirror = material('18 | Mirror glass', (.52, .64, .70), .98, .065)
white = material('19 | Instrument markings', (.85, .91, .86), .08, .45)
orange = material('20 | Needle red', (.93, .055, .006), .15, .28)
for m, strength in [(red, .16), (amber, .12), (lens, .10)]:
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Emission Color'].default_value = m.diffuse_color
    p.inputs['Emission Strength'].default_value = strength


def mesh(name, verts, faces, mat, group='01', smooth=True):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    assert not data.validate(), name + ': invalid mesh'
    bm = bmesh.new()
    bm.from_mesh(data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(data)
    bm.free()
    if smooth:
        for p in data.polygons:
            p.use_smooth = True
    obj = bpy.data.objects.new(name, data)
    groups[group].objects.link(obj)
    obj.parent = root
    data.materials.append(mat)
    return obj


def signed(v, exp):
    return math.copysign(abs(v) ** exp, v)


def loft(name, sections, mat, group='01', sides=32, power=2.6, yc=0):
    verts, faces = [], []
    for x, w, low, high in sections:
        for j in range(sides):
            t = 2*pi*j/sides
            verts.append((x, yc+w*signed(sin(t), 2/power), (low+high)/2+(high-low)/2*signed(cos(t), 2/power)))
    for i in range(len(sections)-1):
        for j in range(sides):
            a = i*sides+j
            b = i*sides+(j+1) % sides
            faces.append((a, b, b+sides, a+sides))
    faces += [tuple(reversed(range(sides))), tuple((len(sections)-1)*sides+j for j in range(sides))]
    obj = mesh(name, verts, faces, mat, group)
    obj.data.polygons[-1].use_smooth = False
    obj.data.polygons[-2].use_smooth = False
    return obj


def ellipsoid(name, center, radii, mat, group='01', nu=32, nv=16, power=2):
    verts, faces = [], []
    for i in range(1, nv):
        t = -pi/2+pi*i/nv
        for j in range(nu):
            a = 2*pi*j/nu
            verts.append((center[0]+radii[0]*signed(cos(t),2/power)*signed(cos(a),2/power), center[1]+radii[1]*signed(cos(t),2/power)*signed(sin(a),2/power), center[2]+radii[2]*signed(sin(t),2/power)))
    for i in range(nv-2):
        for j in range(nu):
            a=i*nu+j; b=i*nu+(j+1)%nu
            faces.append((a,b,b+nu,a+nu))
    bottom=len(verts); verts.append((center[0],center[1],center[2]-radii[2]))
    top=len(verts); verts.append((center[0],center[1],center[2]+radii[2]))
    for j in range(nu):
        faces.append((bottom,(j+1)%nu,j))
        faces.append((top,(nv-2)*nu+j,(nv-2)*nu+(j+1)%nu))
    return mesh(name,verts,faces,mat,group)


def tube(name, points, radius, mat, group='07', sides=8, closed=False):
    pts=[Vector(p) for p in points]
    verts,faces=[],[]
    for i,p in enumerate(pts):
        tangent=(pts[(i+1)%len(pts)]-pts[(i-1)%len(pts)]) if closed else (pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)])
        tangent.normalize()
        ref=Vector((0,0,1)) if abs(tangent.z)<.92 else Vector((0,1,0))
        u=tangent.cross(ref).normalized(); v=tangent.cross(u).normalized()
        for j in range(sides):
            verts.append(tuple(p+radius*(cos(2*pi*j/sides)*u+sin(2*pi*j/sides)*v)))
    for i in range(len(pts) if closed else len(pts)-1):
        k=(i+1)%len(pts)
        for j in range(sides):
            faces.append((i*sides+j,i*sides+(j+1)%sides,k*sides+(j+1)%sides,k*sides+j))
    if not closed:
        faces += [tuple(reversed(range(sides))),tuple((len(pts)-1)*sides+j for j in range(sides))]
    return mesh(name,verts,faces,mat,group)


def cylinder(name, a, b, radius, mat, group='07', sides=16):
    return tube(name,[a,b],radius,mat,group,sides)


def ring_y(name, x, y, z, major, minor, mat, group='02', n=64, m=6):
    verts, faces=[],[]
    for i in range(n):
        t=2*pi*i/n
        for j in range(m):
            a=2*pi*j/m
            r=major+minor*cos(a)
            verts.append((x+r*cos(t),y+minor*sin(a),z+r*sin(t)))
    for i in range(n):
        for j in range(m):
            faces.append((i*m+j,((i+1)%n)*m+j,((i+1)%n)*m+(j+1)%m,i*m+(j+1)%m))
    return mesh(name,verts,faces,mat,group)


def box(name, center, dimensions, mat, group='07', bevel=.003):
    x,y,z=center; a,b,c=[v/2 for v in dimensions]
    verts=[(x+u*a,y+v*b,z+w*c) for u,v,w in [(-1,-1,-1),(-1,-1,1),(-1,1,1),(-1,1,-1),(1,-1,-1),(1,1,-1),(1,1,1),(1,-1,1)]]
    faces=[(0,1,2,3),(4,5,6,7),(0,4,7,1),(3,2,6,5),(1,7,6,2),(0,3,5,4)]
    obj=mesh(name,verts,faces,mat,group,False)
    if bevel:
        mod=obj.modifiers.new('Soft manufactured edges','BEVEL'); mod.width=bevel; mod.segments=2
        mod=obj.modifiers.new('Weighted corner normals','WEIGHTED_NORMAL'); mod.keep_sharp=True
    return obj


def bolt(name, pos, axis=(0,-1,0), radius=.006, mat=steel):
    p=Vector(pos); n=Vector(axis).normalized()
    cylinder(name+' / head',p,p+n*.004,radius,mat,sides=6)
    # The recess is real silhouette detail, not a texture-dependent highlight.
    u=n.cross(Vector((0,0,1))).normalized() if abs(n.z)<.9 else Vector((1,0,0))
    cylinder(name+' / screw slot',p+n*.0043-u*radius*.56,p+n*.0043+u*radius*.56,.00065,black,sides=4)


fonts={}
for key,file in [('bold','arialbi.ttf'),('plain','arial.ttf'),('heavy','ariblk.ttf')]:
    path='C:/Windows/Fonts/'+file
    fonts[key]=bpy.data.fonts.load(path) if os.path.exists(path) else bpy.data.fonts.get('Bfont')


def text(name, body, pos, size, mat, right=(1,0,0), up=(0,0,1), font='bold', align='CENTER'):
    data=bpy.data.curves.new(name,'FONT'); data.body=body; data.size=size; data.font=fonts[font]
    data.align_x=align; data.align_y='CENTER'; data.resolution_u=2
    obj=bpy.data.objects.new(name,data); groups['07'].objects.link(obj); obj.parent=root
    u=Vector(right).normalized(); v=Vector(up).normalized(); n=u.cross(v).normalized()
    obj.rotation_euler=Matrix((u,v,n)).transposed().to_euler(); obj.location=pos
    data.materials.append(mat)
    return obj


# Tires and cast three-spoke wheels, with open spaces between spokes.
wheel_positions=[('Front',-.635),('Rear',.565)]
for tag,cx in wheel_positions:
    cz=.222
    profile=[(-.048,.150),(-.058,.171),(-.059,.190),(-.053,.205),(-.043,.216),(-.027,.222),(0,.224),(.027,.222),(.043,.216),(.053,.205),(.059,.190),(.058,.171),(.048,.150),(.032,.145),(-.032,.145)]
    verts,faces=[],[]; n=80; m=len(profile)
    for i in range(n):
        t=2*pi*i/n
        for y,r in profile:
            verts.append((cx+r*cos(t),y,cz+r*sin(t)))
    for i in range(n):
        for j in range(m):
            faces.append((i*m+j,((i+1)%n)*m+j,((i+1)%n)*m+(j+1)%m,i*m+(j+1)%m))
    mesh(tag+' | rounded tire carcass',verts,faces,rubber,'02')
    # Discrete diagonal tread channels are placed directly on the curved crown.
    verts,faces=[],[]
    for k in range(40):
        t=2*pi*k/40
        for side in [-1,1]:
            for j in range(3):
                y0=side*(.005+j*.015); y1=side*(.005+(j+1)*.015)
                def tr(y,dt):
                    r=.225-.010*(abs(y)/.050)**2
                    a=t+side*y*2.6+dt
                    return (cx+r*cos(a),y,cz+r*sin(a))
                q=len(verts); verts += [tr(y0,-.010),tr(y1,-.010),tr(y1,.010),tr(y0,.010)]
                faces.append(tuple(q+i for i in range(4)))
        q=len(verts)
        for dt,r in [(-.013,.2238),(.013,.2238),(.013,.225),(-.013,.225)]:
            y=-.006 if len(verts)-q<2 else .006
            verts.append((cx+r*cos(t+dt),y,cz+r*sin(t+dt)))
        faces.append(tuple(q+i for i in range(4)))
    mesh(tag+' | chevron tread siping',verts,faces,groove,'02',False)
    rim_profile=[(.108,-.049),(.130,-.049),(.143,-.053),(.148,-.049),(.148,-.040),(.138,-.037),(.134,-.028),(.134,.028),(.138,.037),(.148,.040),(.148,.049),(.143,.053),(.130,.049),(.108,.049)]
    verts,faces=[],[]; n=56; m=len(rim_profile)
    for i in range(n):
        t=2*pi*i/n
        for r,y in rim_profile: verts.append((cx+r*cos(t),y,cz+r*sin(t)))
    for i in range(n):
        for j in range(m): faces.append((i*m+j,((i+1)%n)*m+j,((i+1)%n)*m+(j+1)%m,i*m+(j+1)%m))
    mesh(tag+' | stepped alloy rim barrel',verts,faces,alloy,'02')
    cylinder(tag+' | cast hub',(cx,-.052,cz),(cx,.052,cz),.048,alloy,'02',32)
    for side in [-1,1]:
        ring_y(tag+' | tire bead line '+str(side),cx,side*.056,cz,.177,.0018,rubber,n=56,m=4)
        ring_y(tag+' | machined rim lip '+str(side),cx,side*.051,cz,.141,.0023,chrome,n=56,m=4)
        for k in range(3):
            t=2*pi*k/3+.2
            coords=[]
            for r,a in [(.035,t-.4),(.113,t+.18),(.132,t+.36),(.126,t+.65),(.096,t+.52),(.041,t+.35)]:
                coords.append((cx+r*cos(a),side*.047,cz+r*sin(a)))
            v=coords+[(x,y-side*.018,z) for x,y,z in coords]
            f=[tuple(range(6)),tuple(reversed(range(6,12)))]+[(j,(j+1)%6,(j+1)%6+6,j+6) for j in range(6)]
            o=mesh(tag+' | swept cast spoke '+str(side)+' '+str(k),v,f,alloy,'02',False)
            bevel=o.modifiers.new('Cast edge radius','BEVEL'); bevel.width=.004; bevel.segments=2
            o.modifiers.new('Alloy weighted normals','WEIGHTED_NORMAL')
        cylinder(tag+' | hub cap '+str(side),(cx,side*.051,cz),(cx,side*.058,cz),.028,chrome,'02',24)
        bolt(tag+' axle nut '+str(side),(cx,side*.06,cz),(0,side,0),.010)
        a=4.0
        cylinder(tag+' | valve stem '+str(side),(cx+.126*cos(a),side*.045,cz+.126*sin(a)),(cx+.115*cos(a),side*.067,cz+.115*sin(a)),.003,black,'02',8)
    # Raised sidewall lettering is kept sparse to preserve the silhouette budget.
    text(tag+' tire DUNLOP','DUNLOP',(cx,-.0605,cz+.181),.025,rubber,font='heavy')
    text(tag+' tire size','3.00 - 10',(cx,-.0595,cz-.180),.016,rubber,font='plain')

# Wheel enclosure, fork sliders, dust seals and external brake cable.
for side in [-1,1]:
    cylinder('Front fork | upper '+str(side),(-.455,side*.073,.566),(-.603,side*.073,.257),.014,chrome,'02',16)
    cylinder('Front fork | graphite slider '+str(side),(-.525,side*.074,.445),(-.636,side*.074,.223),.024,graphite,'02',20)
    cylinder('Front fork | dust seal '+str(side),(-.523,side*.074,.448),(-.534,side*.074,.425),.026,black,'02',16)
    bolt('Front axle pinch '+str(side),(-.625,side*.098,.24),(0,side,0),.006)
tube('Front brake cable',[(-.28,-.13,1.03),(-.35,-.17,.83),(-.43,-.15,.61),(-.49,-.108,.43),(-.62,-.105,.25)],.003,black,'02',6)
sections=[(-.866,.018,.427,.442),(-.845,.060,.435,.463),(-.79,.079,.442,.485),(-.70,.085,.451,.511),(-.61,.086,.451,.515),(-.52,.078,.443,.499),(-.455,.052,.432,.47),(-.432,.010,.425,.447)]
loft('Front | close fitting wheel fender',sections,blue,'01',32,2.4)

# One-piece sculpted outer apron with a curved crown and rearward swept sides.
apron=[(.444,-.827,.154),(.462,-.836,.181),(.50,-.802,.207),(.55,-.749,.225),(.61,-.680,.232),(.68,-.602,.228),(.75,-.525,.213),(.82,-.446,.181),(.875,-.388,.150),(.927,-.341,.114),(.950,-.323,.082)]
def apron_point(z,x,w,u,back=False):
    return (x+.115*abs(u)**2+(.035 if back else 0),w*u*(.97 if back else 1),z+.010*(1-u*u))
for back,mat,name in [(False,blue,'Apron | sapphire outer shield'),(True,graphite,'Apron | textured inner leg shield')]:
    verts,faces=[],[]; nu=24
    for z,x,w in apron:
        for j in range(nu+1): verts.append(apron_point(z,x,w,-1+2*j/nu,back))
    for i in range(len(apron)-1):
        for j in range(nu):
            a=i*(nu+1)+j; faces.append((a,a+1,a+1+nu+1,a+nu+1))
    obj=mesh(name,verts,faces,mat,'01')
    mod=obj.modifiers.new('Injection molded wall','SOLIDIFY'); mod.thickness=.004
    mod=obj.modifiers.new('Mold edge highlight','BEVEL'); mod.width=.002; mod.segments=2
for side in [-1,1]:
    tube('Apron | perimeter rubber seam '+str(side),[apron_point(z,x,w,side) for z,x,w in apron],.0035,black,'01',6)
    # Visible grey lower return ties the leg shield into the footboard.
    pts=[(-.711,side*.197,.503),(-.61,side*.205,.419),(-.48,side*.206,.32),(-.32,side*.207,.257),(-.12,side*.207,.245),(.10,side*.200,.26),(.30,side*.183,.323),(.43,side*.157,.408)]
    tube('Lower apron | molded edge '+str(side),pts,.012,graphite,'01',10)
loft('Floor | wraparound graphite lower sill',[(-.58,.14,.374,.425),(-.52,.185,.310,.382),(-.43,.205,.245,.329),(-.31,.213,.207,.293),(-.13,.213,.197,.285),(.06,.205,.210,.299),(.23,.19,.248,.339),(.38,.166,.326,.407),(.48,.125,.393,.447)],graphite,'03',32,4)
loft('Floor | molded rubber footboard',[(-.34,.151,.287,.299),(-.30,.178,.283,.299),(-.17,.181,.281,.296),(.00,.178,.292,.307),(.15,.165,.317,.330),(.24,.134,.346,.359)],black,'03',24,6)
for side in [-1,1]:
    for j in range(11):
        x=-.265+j*.037; z=.300+max(x+.1,0)*.13
        tube('Footboard | anti slip rib '+str(side)+' '+str(j),[(x,side*.07,z),(x+.015,side*.145,z+.001)],.0019,graphite,'03',4)
    tube('Footboard | perimeter groove '+str(side),[(-.30,side*.158,.301),(-.20,side*.17,.298),(-.04,side*.169,.308),(.10,side*.152,.328),(.205,side*.122,.352)],.0025,graphite,'03',5)
    for x,z in [(-.30,.265),(.16,.289)]: bolt('Floor pan fastener '+str(side)+str(x),(x,side*.209,z),(0,side,0),.005)
box('Footboard | battery access cover',(-.12,0,.299),(.13,.115,.006),graphite,'03',.011)
for x in [-.167,-.073]: bolt('Battery hatch screw '+str(x),(x,0,.303),(0,0,1),.0038)

# Exterior underseat pedestal and separately readable painted tail shell.
loft('Seat | underseat charcoal pedestal',[(-.047,.075,.355,.674),(-.023,.129,.333,.705),(.022,.160,.334,.733),(.12,.181,.360,.751),(.26,.193,.417,.775),(.41,.19,.475,.795),(.56,.162,.529,.810),(.68,.09,.599,.809)],black,'03',32,3)
loft('Tail | sculpted sapphire side body',[(.095,.080,.479,.719),(.135,.150,.465,.739),(.23,.195,.472,.765),(.36,.220,.502,.793),(.49,.225,.551,.823),(.61,.212,.602,.840),(.72,.178,.645,.841),(.80,.130,.669,.817),(.832,.065,.682,.787),(.84,.012,.696,.759)],blue,'01',40,2.9)
for side in [-1,1]:
    tube('Tail | lower panel split '+str(side),[(.145,side*.147,.477),(.25,side*.195,.482),(.38,side*.214,.526),(.52,side*.211,.58),(.67,side*.182,.638),(.78,side*.124,.68)],.0025,black,'01',6)
    # Recessed rear handhold: dark pocket and a separate raised surround.
    pts=[]
    for j in range(32):
        t=2*pi*j/32
        pts.append((.568+.084*cos(t),side*(.215+.002*cos(t)),.758+.022*sin(t)+.023*cos(t)))
    mesh('Tail | handhold pocket '+str(side),pts,[tuple(range(32))],black,'01',False)
    tube('Tail | oval handhold rim '+str(side),pts,.008,graphite,'01',8,True)
    bolt('Tail | seat lock '+str(side),(.681,side*.180,.798),(0,side,0),.012,chrome)
    cylinder('Tail | lock center '+str(side),(.681,side*.184,.798),(.681,side*.19,.798),.006,black,sides=12)

seat_sections=[(-.063,.037,.684,.731),(-.05,.105,.682,.755),(-.023,.155,.682,.780),(.025,.179,.686,.789),(.11,.191,.691,.787),(.21,.194,.702,.786),(.31,.190,.718,.795),(.41,.185,.738,.814),(.51,.177,.758,.839),(.60,.162,.779,.861),(.67,.139,.790,.872),(.721,.093,.797,.862),(.744,.032,.808,.839)]
loft('Seat | sculpted pebbled vinyl saddle',seat_sections,leather,'03',48,3.0)
for side in [-1,1]:
    pts=[(x,side*w*.984,low+(high-low)*.40) for x,w,low,high in seat_sections[1:-1]]
    tube('Seat | lower welt '+str(side),pts,.0022,black,'03',6)
    pts=[(x,side*w*.91,low+(high-low)*.70) for x,w,low,high in seat_sections[1:-1]]
    tube('Seat | stitched contour '+str(side),pts,.0008,stitch,'03',5)
    for j in range(29):
        x=.007+j*.022; z=.754+max(x-.24,0)*.215
        y=side*(.179-max(x-.36,0)*.17)
        cylinder('Seat | stitch '+str(side)+' '+str(j),(x-.0017,y,z),(x+.0017,y,z),.0005,stitch,'03',4)
text('Seat | rear SUZUKI emboss','SUZUKI',(.744,0,.827),.022,stitch,right=(0,1,0),up=(0,0,1),font='heavy')

# Steering nacelle, wide oval headlamp, integrated amber indicators.
cylinder('Steering | column',(-.362,0,.885),(-.266,0,1.044),.036,black,'04',20)
ellipsoid('Handlebar | lower nacelle',(-.320,0,1.034),(.117,.229,.061),black,'04',40,14,2.6)
ellipsoid('Handlebar | sapphire upper nacelle',(-.327,0,1.068),(.118,.224,.055),blue,'04',40,14,2.7)
for side in [-1,1]:
    cylinder('Handlebar | exposed bar '+str(side),(-.28,side*.185,1.055),(-.25,side*.346,1.052),.0115,steel,'04',12)
    cylinder('Handlebar | grip '+str(side),(-.267,side*.244,1.055),(-.245,side*.356,1.051),.019,black,'04',20)
    for j in range(12):
        y=side*(.25+j*.0085); x=-.266+(abs(y)-.244)*.196
        cylinder('Handlebar | grip rib '+str(side)+' '+str(j),(x,y,1.054),(x+.0006,y+side*.002,1.054),.020,graphite,'04',16)
    cylinder('Handlebar | end plug '+str(side),(-.245,side*.355,1.051),(-.243,side*.363,1.051),.0205,black,'04',16)
    box('Handlebar | switch housing '+str(side),(-.272,side*.224,1.057),(.055,.043,.049),black,'04',.009)
    box('Handlebar | thumb switch '+str(side),(-.237,side*.222,1.053),(.011,.020,.012),graphite,'04',.002)
    box('Handlebar | starter / horn '+str(side),(-.248,side*.222,1.034),(.008,.014,.010),orange if side==1 else graphite,'04',.002)
    tube('Handlebar | brake lever '+str(side),[(-.312,side*.214,1.042),(-.335,side*.247,1.037),(-.335,side*.302,1.031),(-.321,side*.358,1.026)],.0045,chrome,'04',8)
    ellipsoid('Handlebar | lever safety ball '+str(side),(-.321,side*.358,1.026),(.007,.007,.007),chrome,'04',12,8)
    bolt('Brake lever pivot '+str(side),(-.311,side*.219,1.063),(0,0,1),.0055)
    cylinder('Mirror | threaded mount '+str(side),(-.287,side*.174,1.092),(-.293,side*.179,1.125),.009,black,'04',12)
    tube('Mirror | bent stalk '+str(side),[(-.291,side*.178,1.114),(-.313,side*.218,1.166),(-.333,side*.282,1.270),(-.336,side*.305,1.296)],.005,steel,'04',10)
    ellipsoid('Mirror | black shell '+str(side),(-.344,side*.322,1.333),(.024,.058,.078),black,'04',28,16,2.35)
    ellipsoid('Mirror | silver glass '+str(side),(-.322,side*.322,1.334),(.003,.049,.067),mirror,'04',28,12,2.2)


def lens_patch(name, center, horizontal, vertical, mat, group='05', nu=40, rings=5, bulge=.006):
    center=Vector(center); u=Vector(horizontal); v=Vector(vertical); normal=u.cross(v).normalized()
    verts=[tuple(center+normal*bulge)]; faces=[]
    for k in range(1,rings+1):
        r=k/rings
        for j in range(nu):
            a=2*pi*j/nu
            verts.append(tuple(center+u*signed(cos(a),.72)*r+v*signed(sin(a),.72)*r+normal*bulge*(1-r*r)))
    for j in range(nu): faces.append((0,1+j,1+(j+1)%nu))
    for k in range(rings-1):
        for j in range(nu):
            a=1+k*nu+j; b=1+k*nu+(j+1)%nu
            faces.append((a,b,b+nu,a+nu))
    return mesh(name,verts,faces,mat,group)


lampcenter=(-.446,0,1.050)
lens_patch('Headlamp | black gasket',(-.443,0,1.050),(0,-.140,0),(0,0,.050),black)
lens_patch('Headlamp | silver reflector',(-.447,0,1.050),(0,-.131,0),(0,0,.044),chrome)
lens_patch('Headlamp | curved acrylic lens',(-.453,0,1.050),(0,-.124,0),(0,0,.039),lens,nu=40,rings=5)
pts=[(-.452,-.130*signed(cos(2*pi*j/48),.72),1.050+.045*signed(sin(2*pi*j/48),.72)) for j in range(48)]
tube('Headlamp | chrome perimeter bezel',pts,.003,chrome,'05',6,True)
for j in range(-15,16):
    y=j*.0072; h=.034*max(0,1-(abs(y)/.124)**3)**.5
    tube('Headlamp | vertical molded flute '+str(j),[(-.460,y,1.050-h),(-.463,y,1.05),(-.460,y,1.05+h)],.0009,chrome,'05',4)
for z in [1.037,1.060]: tube('Headlamp | horizontal prism '+str(z),[(-.463,-.11,z),(-.465,0,z),(-.463,.11,z)],.0012,lens,'05',4)
for side in [-1,1]:
    lens_patch('Headlamp | indicator gasket '+str(side),(-.418,side*.177,1.052),(0,-side*.037,0),(-.014,0,.032),black,nu=24,rings=2)
    lens_patch('Headlamp | amber turn signal '+str(side),(-.423,side*.177,1.052),(0,-side*.032,0),(-.013,0,.027),amber,nu=24,rings=3)
    for j in range(5):
        y=side*(.153+j*.011)
        cylinder('Indicator | prism '+str(side)+' '+str(j),(-.432,y,1.037),(-.432,y,1.069),.001,amber,'05',4)

# Rider-facing analog speedometer, including ticks, needle, odometer and telltales.
dashcenter=Vector((-.256,0,1.107)); du=Vector((0,1,0)); dv=Vector((-.80,0,.60)); dn=du.cross(dv)
lens_patch('Dashboard | raised surround',dashcenter,du*.099,dv*.050,graphite,'04',nu=36,rings=3,bulge=.002)
lens_patch('Dashboard | instrument dial',dashcenter+dn*.003,du*.088,dv*.041,black,'04',nu=36,rings=3,bulge=.001)
def dp(a,b,c=.005): return tuple(dashcenter+du*a+dv*b+dn*c)
for i in range(25):
    a=pi*.12+pi*.76*i/24
    r=.034; b=.029 if i%4==0 else .031
    tube('Speedometer | tick '+str(i),[dp(cos(a)*r*2.1,sin(a)*r-.010),dp(cos(a)*b*2.1,sin(a)*b-.010)],.00065,white,'04',4)
for i,label in enumerate(['0','10','20','30','40','50','60']):
    a=pi*.12+pi*.76*i/6
    text('Speedometer | '+label,label,dp(cos(a)*.052,sin(a)*.022-.010,.006),.007,white,right=du,up=dv,font='plain')
tube('Speedometer | red needle',[dp(0,-.013,.007),dp(.045,.010,.007)],.0011,orange,'04',5)
text('Speedometer | units','km/h',dp(0,-.002,.007),.0055,white,right=du,up=dv,font='plain')
text('Speedometer | odometer','0 1 2 8 6',dp(0,-.023,.007),.0065,white,right=du,up=dv,font='plain')
for side in [-1,1]:
    ellipsoid('Dashboard | telltale '+str(side),dp(side*.071,-.018,.006),(.003,.003,.0015),amber if side==1 else white,'04',12,6)

# Tail light pack and long rear mudguard.
lens_patch('Tail | rear lamp gasket',(.832,0,.752),(0,.126,0),(0,0,.044),black,nu=32,rings=3)
lens_patch('Tail | ruby stop lens',(.838,0,.758),(0,.084,0),(0,0,.034),red,nu=32,rings=4)
for side in [-1,1]:
    lens_patch('Tail | amber indicator '+str(side),(.814,side*.111,.736),(.026,side*.030,0),(0,0,.041),amber,nu=24,rings=3)
    for j in range(5):
        y=side*(.035+j*.013)
        tube('Tail lamp | molded prism '+str(side)+' '+str(j),[(.844,y,.734),(.846,y,.760),(.843,y,.785)],.0012,red,'05',4)
loft('Rear | long mudguard',[(.758,.070,.469,.676),(.800,.075,.432,.642),(.852,.074,.368,.551),(.907,.068,.307,.425),(.951,.051,.284,.316),(.960,.018,.285,.301)],black,'06',16,6)
box('Rear | license bracket',(.877,0,.422),(.011,.152,.078),black,'06',.004)
text('Rear mudguard | Suzuki','SUZUKI',(.886,0,.433),.019,stitch,right=(0,1,0),up=(0,0,1),font='heavy')
box('Rear | red reflector',(.926,0,.342),(.008,.070,.024),red,'05',.004)

# Only the visible outside of drivetrain and exhaust is modeled.
loft('Drive | cast CVT outer casing',[(.132,.025,.171,.310),(.17,.068,.144,.339),(.27,.079,.135,.348),(.40,.080,.135,.328),(.53,.077,.148,.310),(.64,.065,.172,.292),(.674,.025,.197,.263)],engine,'06',28,3.2,yc=.110)
for side in [-1,1]:
    if side==1:
        cylinder('CVT | circular clutch boss',(.555,.183,.226),(.555,.202,.226),.064,engine,'06',32)
        ring_y('CVT | clutch cover seam',.555,.204,.226,.056,.0018,black,'06',40,4)
        for j in range(5):
            a=2*pi*j/5
            bolt('CVT | perimeter screw '+str(j),(.555+.047*cos(a),.206,.226+.047*sin(a)),(0,1,0),.004)
    else:
        loft('Exhaust | muffler body',[(.342,.022,.332,.429),(.39,.059,.306,.459),(.52,.067,.300,.475),(.67,.064,.310,.470),(.77,.050,.326,.443),(.811,.023,.350,.407)],engine,'06',24,3,yc=-.171)
        loft('Exhaust | sculpted graphite heat shield',[(.353,.012,.352,.409),(.39,.024,.333,.444),(.51,.030,.329,.464),(.65,.032,.339,.462),(.754,.022,.360,.435),(.781,.007,.381,.411)],graphite,'06',24,3.2,yc=-.236)
        for x,z in [(.402,.386),(.686,.419),(.746,.391)]: bolt('Heat shield screw '+str(x),(x,-.270,z),(0,-1,0),.0058)
        tube('Exhaust | steel outlet',[(.765,-.16,.348),(.818,-.16,.34),(.85,-.16,.335)],.019,steel,'06',12)
        cylinder('Exhaust | dark outlet bore',(.849,-.16,.335),(.855,-.16,.334),.013,black,'06',12)
        tube('Exhaust | front pipe',[(.23,-.11,.25),(.29,-.17,.27),(.35,-.185,.332)],.014,steel,'06',12)
        tube('Exhaust | heat shield pressed groove',[(.411,-.266,.359),(.51,-.269,.355),(.65,-.270,.37),(.73,-.258,.386)],.0018,black,'06',5)
        cylinder('Rear | visible drum housing',(.565,-.058,.222),(.565,-.102,.222),.058,engine,'06',28)
        bolt('Rear | axle nut',(.565,-.108,.222),(0,-1,0),.009)

# Exposed rear shock with actual helical spring.
shock_a=Vector((.484,-.125,.350)); shock_b=Vector((.439,-.125,.607))
cylinder('Rear shock | chrome shaft',shock_a,shock_b,.009,chrome,'06',12)
cylinder('Rear shock | lower body',shock_a,shock_a.lerp(shock_b,.46),.018,steel,'06',16)
axis=shock_b-shock_a; n=axis.normalized(); u=n.cross(Vector((0,1,0))).normalized(); v=n.cross(u)
pts=[]
for j in range(129):
    t=j/128; p=shock_a+axis*(.23+.64*t)+.026*(u*cos(2*pi*8*t)+v*sin(2*pi*8*t)); pts.append(p)
tube('Rear shock | eight turn steel spring',pts,.0042,steel,'06',6)
for p in [shock_a,shock_b]:
    cylinder('Rear shock | spring perch '+str(p.z),p-n*.006,p+n*.006,.032,steel,'06',12)
    bolt('Rear shock | mounting eye '+str(p.z),(p.x,-.147,p.z),(0,-1,0),.007)

# Center stand and kick starter: visible exterior details, no frame internals.
for side in [-1,1]:
    tube('Center stand | leg '+str(side),[(.255,side*.075,.215),(.292,side*.086,.106),(.258,side*.105,.030),(.307,side*.148,.018)],.009,steel,'06',8)
    cylinder('Center stand | ground pad '+str(side),(.284,side*.149,.018),(.339,side*.149,.018),.010,black,'06',8)
cylinder('Center stand | pivot',(.255,-.10,.212),(.255,.10,.212),.014,steel,'06',12)
tube('Center stand | foot tang',[(.277,-.10,.054),(.335,-.204,.027),(.459,-.236,.028)],.007,steel,'06',8)
tube('Kick start | lever',[(.441,.215,.242),(.359,.221,.207),(.272,.222,.208),(.246,.248,.214)],.007,steel,'06',8)
cylinder('Kick start | ribbed rubber foot',(.245,.242,.214),(.245,.289,.214),.011,black,'06',12)

# Black luggage rack with slats, mounting rails and downturned rear ends.
for side in [-1,1]:
    tube('Rack | support bracket '+str(side),[(.672,side*.109,.770),(.724,side*.126,.880),(.864,side*.131,.895)],.010,black,'06',8)
    tube('Rack | outer rail '+str(side),[(.704,side*.142,.888),(.795,side*.154,.903),(.970,side*.154,.906),(.983,side*.147,.903),(.983,side*.147,.883)],.008,black,'06',8)
for j in range(5):
    x=.748+j*.052
    box('Rack | cross slat '+str(j),(x,0,.901),(.018,.297,.012),black,'06',.003)
for side in [-1,1]:
    for x in [.752,.943]: bolt('Rack bolt '+str(side)+str(x),(x,side*.117,.910),(0,0,1),.004)

# Body graphics are geometry-backed lettering and flat vinyl sweeps, not baked maps.
for side in [-1,1]:
    right=Vector((-side,0,.20)); up=Vector((side*.20,0,1)); normal=right.cross(up).normalized()
    pos=Vector((.486,side*.225,.653))
    text('Tail decal | gold outline '+str(side),"Let's II",pos,.066,gold,right,up)
    text('Tail decal | pearl face '+str(side),"Let's II",pos+normal*.0007+Vector((0,0,.001)),.061,cream,right,up)
    text('Tail decal | Suzuki subline '+str(side),'SUZUKI  /  50',pos+Vector((.015,side*.0008,-.037)),.0105,cream,right,up,font='plain')
    coords=[(.296,side*.212,.544),(.372,side*.226,.570),(.585,side*.215,.638),(.668,side*.198,.671),(.572,side*.216,.618),(.354,side*.222,.548)]
    mesh('Tail decal | gold speed sweep '+str(side),coords,[tuple(range(6))],gold,'07',False)
    coords=[(.314,side*.214,.538),(.399,side*.229,.559),(.612,side*.208,.637),(.54,side*.222,.600),(.383,side*.224,.546)]
    mesh('Tail decal | pearl speed sweep '+str(side),coords,[tuple(range(5))],cream,'07',False)

front_right=(0,-1,0); front_up=(.68,0,.733)
text('Apron decal | Lets II shadow',"Let's II",(-.623,0,.688),.052,gold,front_right,front_up)
text('Apron decal | Lets II pearl',"Let's II",(-.625,0,.690),.048,cream,front_right,front_up)
text('Apron decal | Suzuki','SUZUKI',(-.390,0,.880),.021,alloy,front_right,front_up,font='heavy')
text('Apron decal | small technical line','SUZUKI  TWO STROKE',(-.654,0,.653),.010,cream,front_right,front_up,font='plain')
text('Apron | red vintage emblem','SUZUKI',(-.810,0,.493),.022,cream,front_right,front_up,font='heavy')
for side in [-1,1]:
    for z,x,w in [apron[2],apron[6],apron[9]]:
        p=apron_point(z,x,w,side*.88,True)
        bolt('Apron | trim screw '+str(side)+str(z),p,(1,0,0),.004)

# Inner shield ignition and small bag hook are visible to the rider.
cylinder('Ignition | chrome ring',(-.373,.072,.846),(-.362,.072,.846),.014,chrome,'07',20)
cylinder('Ignition | black face',(-.361,.072,.846),(-.358,.072,.846),.011,black,'07',16)
cylinder('Ignition | key slot',(-.357,.069,.841),(-.357,.075,.850),.001,steel,'07',4)
tube('Inner shield | bag hook',[(-.386,0,.790),(-.353,0,.781),(-.345,0,.801)],.0055,black,'07',8)

# Presentation lives outside the model collection and is excluded from its budget.
floor_mat=material('STUDIO | warm grey',(.23,.25,.28),.12,.37)
ground=bpy.data.meshes.new('Studio ground')
ground.from_pydata([(-200,-200,-.004),(-200,200,-.004),(200,200,-.004),(200,-200,-.004)],[],[(0,1,2,3)])
obj=bpy.data.objects.new('STUDIO | ground',ground); studio.objects.link(obj); ground.materials.append(floor_mat)
world=bpy.data.worlds.new('Suzuki | studio world'); world.use_nodes=True
world.node_tree.nodes.get('Background').inputs[0].default_value=(.14,.17,.23,1)
world.node_tree.nodes.get('Background').inputs[1].default_value=.42
scene.world=world
def aim(obj,target): obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
def area(name,loc,power,color,size,target,size_y=None):
    data=bpy.data.lights.new(name,'AREA'); data.energy=power; data.color=color
    data.shape='DISK' if size_y is None else 'RECTANGLE'; data.size=size
    if size_y is not None: data.size_y=size_y
    o=bpy.data.objects.new(name,data); studio.objects.link(o); o.location=loc; aim(o,target)
area('STUDIO | large softbox',(-2.4,-3.6,4.0),410,(.85,.92,1),3,(0,0,.5),1.8)
area('STUDIO | paint rim strip',(1.4,1.8,2.7),530,(.71,.83,1),2.5,(0,0,.65),.55)
area('STUDIO | warm fill',(-.4,3,1.8),290,(1,.86,.71),2.3,(0,0,.5),2)
area('STUDIO | front reflector',(-3,.3,1.5),150,(1,1,1),1.8,(-.4,0,.6),.8)
cam_data=bpy.data.cameras.new('Suzuki | hero camera'); cam=bpy.data.objects.new('Suzuki | hero camera',cam_data); studio.objects.link(cam)
cam.location=(-2.65,-3.5,1.95); aim(cam,(.02,0,.66)); cam_data.type='ORTHO'; cam_data.ortho_scale=2.25; cam_data.lens=55
scene.camera=cam
scene.render.engine='CYCLES'
scene.cycles.samples=40
scene.cycles.use_denoising=True
scene.render.resolution_x=1600; scene.render.resolution_y=1400; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX'
scene.render.film_transparent=False
scene.render.filepath=os.path.join(OUT,'Suzuki_Lets_II_hero.png')

bpy.context.view_layer.update()
# Real mesh counts include evaluated bevels, text tessellation and both wheel sides.
depsgraph=bpy.context.evaluated_depsgraph_get()
counts={'objects':0,'faces':0,'triangles':0,'vertices':0}
for o in model.all_objects:
    if o.type not in {'MESH','FONT','CURVE'}: continue
    ev=o.evaluated_get(depsgraph); me=ev.to_mesh()
    me.calc_loop_triangles()
    counts['objects']+=1; counts['faces']+=len(me.polygons); counts['triangles']+=len(me.loop_triangles); counts['vertices']+=len(me.vertices)
    ev.to_mesh_clear()
assert counts['faces']>5000 and counts['triangles']>10000, counts
assert len([o for o in model.all_objects if o.type=='MESH'])>70
root['budget_evaluated']=json.dumps(counts)
root['original_scene_preserved']=source_scene.name
for o in bpy.context.selected_objects: o.select_set(False)
root.select_set(True); bpy.context.view_layer.objects.active=root
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        a.spaces.active.region_3d.view_perspective='CAMERA'
        a.spaces.active.overlay.show_overlays=False
        a.spaces.active.shading.type='MATERIAL'
        a.spaces.active.shading.use_scene_world=False
        a.spaces.active.shading.use_scene_lights=False
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'Suzuki_Lets_II.blend'),check_existing=True)
result={'scene':scene.name,'saved':bpy.data.filepath,'counts':counts,'original_scene_preserved':source_scene.name}
