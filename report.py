"""Render the technical note for the archived benchmark."""
import csv
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.lib.colors import HexColor

rows = list(csv.DictReader(open('results/summary.csv')))
c = Canvas('DefectTrace.pdf', pagesize=A4)
c.setTitle('DefectTrace | Scratch retention under unknown resizing')
ink, teal, gray = '#112C35', '#006C63', '#465F65'


def label(x,y,s,size=11,bold=False,color=ink):
    c.setFillColor(HexColor(color))
    c.setFont('Helvetica-Bold' if bold else 'Helvetica',size)
    c.drawString(x,y,str(s))


def rect(x,y,w,h,color):
    c.setFillColor(HexColor(color))
    c.rect(x,y,w,h,fill=1,stroke=0)


def start(n,title):
    global y
    label(44,795,'DEFECTTRACE    /    COMPUTER VISION                                       RESEARCH NOTE     0'+str(n),10,True,teal)
    rect(44,778,507,1,teal)
    label(44,735,title,24,True)
    label(44,32,'SUNDAS MALIK     /     DEC 2026                                      EXPERIMENTAL PROTOTYPE     '+str(n)+' / 3',9,True,gray)
    y=702


def h(s):
    global y
    label(44,y,s,15,True,teal)
    y-=21


def p(s):
    global y
    for line in simpleSplit(s,'Helvetica',11.5,503):
        label(44,y,line,11.5)
        y-=16
    y-=11


def end():
    print('bottom',y)
    assert y>35
    c.showPage()


start(1,'Can resizing erase a scratch?')
p('Before a vision model inspects a part, software often shrinks the camera frame. DefectTrace uses two test images to reverse-engineer how much scratch contrast survives that step. It then chooses which shifted copies of the input to process.')
h('One scratch, four possible starting positions')
p('Each square shows a one-pixel line after 4x downsampling with nearest sampling. The source line moves one pixel between trials. The input contrast stays constant.')
from defecttrace import chart, resize
out = resize(chart(), 'NEAREST')
for i in range(4):
    x=44+129*i
    label(x,y,'POSITION '+str(i),9,True,gray)
    for j,v in enumerate(out[5,6+i*12:11+i*12]):
        rect(x+21*j,y-96,21,82,'#%02x%02x%02x'%(v,v,v))
    label(x,y-115,'100% retained' if i==2 else '0% retained',11,True,teal if i==2 else gray)
y-=150
h('How many views are worth processing?')
p('At a 22% contrast threshold, the adaptive schedule kept 99.58% of the cases retained by a full sweep, using 53% fewer views. That comparison excludes the one-time calibration cost.')
for name,n,v in [('Single view',3326,9),('Adaptive',4006,17),('Full sweep',4023,36)]:
    label(44,y,name,11,True)
    rect(140,y-2,260,12,'#E3EEED')
    rect(140,y-2,260*n/4320,12,teal)
    label(410,y,f'{n:,}   /   {v} views',11,True)
    y-=27
y-=6
p('Counts pool 4,320 paired synthetic cases across nine processing paths. Views are summed across paths per scene. These are signal measurements. A detector could still miss a retained scratch or raise a false alarm.')
h('What this adds')
p('The test links a measured position response to an exact, minimum-view decision. It can recommend shifts even when no reference filter matches. The strongest practical result is the trade-off between processing cost and contrast coverage. The two-view optimizer had no advantage over a fixed two-pixel shift on the eight library paths.')
end()
start(2,'From two probes to a shift schedule')
h('01   Measure the black box')
p('A 256 x 256 chart places isolated dark bars of intensity 64 on a field of 192. A second image contains only the field. Each width from one to three pixels appears in two orientations at all four starting phases. The output is 64 x 64. Subtract the chart output from the flat output, average along four interior pixels of each bar, take the peak across five perpendicular positions and divide by 128.')
p('The resulting 24 values R(o,w,p) describe the response to orientation o, width w and phase p. Separately, compare every output pixel with six Pillow references. An exact match is behavioral agreement on these inputs. Many different programs could produce the same observations.')
h('02   Predict which shifts will help')
p('For a set D of diagonal source shifts, the predicted retained fraction for one cell is')
rect(44,y-13,506,38,'#E3EEED')
label(62,y,'B(o,w,p,D) = max over d in D of R(o,w,(p + d) mod 4)',13,True,teal)
y-=40
p('Count cells with B at least t. At fixed budget maximize this count, then the worst response, then the mean. For minimum cost, increase the budget until the count equals the four-shift ceiling. The guard variant also requires coverage at t minus 1/128. The peak policy requires every phase to reach the maximum for its orientation and width.')
h('03   Why the minimum is exact on the chart')
p('All four shifts visit every phase. Each orientation-width pair therefore contributes either four reachable cells or zero at a given threshold. No subset can exceed that bound. Exactly eight subsets contain zero. Searching them by size and stopping at the first budget attaining the bound proves minimality. This assumes a periodic, translation-consistent interior response. It gives no guarantee on unseen textures or arbitrary angles.')
h('04   Evaluate away from the chart')
p('Twenty seeded textured sheets each carry twelve finite 48-pixel scratches. Contrast is 64, 96 or 120. Transposition supplies the second orientation. For every shift, subtract the scratched output from its clean counterpart. Average six central pixels along the scratch and take the maximum across six nearby positions, divided by input contrast. Clean images are evaluation controls only.')
p('Six Pillow paths, two ImageMagick paths and one deliberately sparse two-tap sampler each process the same 480 cases. The sampler averages offsets (1,1) and (3,3) in each four-pixel block. Circular shifts are confined to the benchmark with defects away from boundaries.')
end()
start(3,'Results and failure analysis')
h('Cases retaining at least 22% of source contrast')
cols=[44,190,252,312,376,439,506]
for x,s in zip(cols,['Path','Single','0 + 2','Best 2','Adapt','Views','All 4']):
    label(x,y,s,10,True,teal)
y-=21
for i,r in enumerate(r for r in rows if r['threshold']=='0.22'):
    if not i%2:
        rect(42,y-5,508,19,'#EAF3F2')
    for x,s in zip(cols,[r['method'].replace('_',' '),r['single'],r['fixed02'],r['planned2'],r['adaptive'],len(r['schedule'].split('+')),r['sweep']]):
        label(x,y,s,10)
    y-=20
y-=6
p('Each row has 480 cases. Best 2 uses the chart only. IM means ImageMagick. All six Pillow paths matched their own references. The other three returned no exact match. This checks implementation consistency, with limited evidence for identifying unseen systems.')
h('The useful exception and the 17 misses')
p('A two-pixel shift repeats the parity of the two-tap sampler. A one-pixel shift swaps parity and raises coverage from 400 to 480. This constructed case explains the entire equal-budget gain. For bilinear and IM Triangle the chart peak of a thin line is close to 22%. Texture and integer rounding moved nine and eight cases over threshold during a full sweep. The exploratory guard recovered four of these at two extra views. Preserving all chart peaks required 34 views and matched the full sweep here.')
h('Sensitivity and next experiment')
p('At 15%, adaptive coverage was 4,320 of 4,320 with 13 views. At 30%, it was 3,194 versus 3,200 with 18 versus 36 views. These thresholds are exploratory. Cases share scenes and operators, so pooled counts are descriptive. There is no claim of independent trials, universal novelty or measured latency savings.')
p('Next, freeze thresholds on separate calibration parts. Compare single, fixed and adaptive views on labeled fabric from held-out rolls. Include oblique defects, compression and clean controls. Report recall at matched false alarms, latency and paired intervals resampled by roll.')
h('Prior work and provenance')
for s in ['Zhang. Making Convolutional Networks Shift-Invariant Again. ICML 2019.', 'Bell-Kligler et al. Blind Super-Resolution Kernel Estimation using an Internal-GAN. NeurIPS 2019.', 'Parmar et al. On Aliased Resizing and Surprising Subtleties in GAN Evaluation. CVPR 2022.', 'AI-assisted implementation, experiments and writing. Independent replication pending.']:
    label(44,y,s,10,False,gray)
    y-=15
end()
c.save()
