from docx import Document
from docx.shared import Pt
import content6 as C
c = Document(); st = c.styles['Normal']; st.font.name = 'Times New Roman'; st.font.size = Pt(12); st.paragraph_format.space_after = Pt(8)
L = ['30 November 2026', 'The Editor-in-Chief\nReliability Engineering & System Safety', 'Dear Editor,',
 f'I am pleased to submit the manuscript "{C.TITLE}" for consideration as a research article in Reliability Engineering & System Safety.',
 'Conformal prediction is increasingly used to attach distribution-free intervals to remaining-useful-life (RUL) predictions, with the implicit promise that a 95% lower bound keeps failures rare. Using the 709 run-to-failure engines of NASA C-MAPSS and a protocol fixed before any result was computed, the manuscript shows that this promise does not hold: conformal bounds reached their nominal per-cycle coverage, yet replacing when the bound reached the lead time let between 0.4% and 32% of engines fail, depending on the calibration, because a replacement is triggered by the first crossing of a noisy bound. Conformal risk control, which calibrates the replacement threshold on whole engines, kept the failure fraction below the target at every level from 1% to 20%, at a cost 9% above a cost-tuned policy, and a distribution-shift test shows that all guarantees fail when a new fault mode appears.',
 'The work turns a statistical guarantee into a risk-controlled maintenance decision and states the conditions under which that guarantee holds. I believe it fits the journal\'s scope in risk-based maintenance, prognostics and the reliability of data-driven decision-making.',
 'Related work. The base models and cost model come from a companion manuscript by the author under review at Computers & Industrial Engineering (CAIE-D-26-09859), which addresses a different question (accuracy versus cost of RUL models) and is cited in the third person. Other manuscripts by the author on label-free alarms are under review at the International Journal of Prognostics and Health Management (ID 5276, with Dr. S. Rezapour), Measurement (MEAS-D-26-23157), Quality and Reliability Engineering International (QRE-26-02892) and the Journal of Risk and Reliability (JRR-26-0648). The present manuscript does not repeat their analyses. Copies can be provided on request.',
 'This manuscript is original, has not been published, and is not under consideration elsewhere. All data are public, and the protocol, code and results are openly available (link on the title page). There are no competing interests and no funding. The use of AI tools is declared in the manuscript.',
 'Thank you for considering this submission.',
 'Sincerely,\nBhavjeet Singh Hora\nCollege of Engineering and Computing, Florida International University, 11200 SW 8th Street, Miami, FL 33199, USA\nbhavjeetsinghh@gmail.com | +1 786 942 9575 | ORCID 0009-0004-1991-0108']
for t in L:
    p = c.add_paragraph()
    for i, line in enumerate(t.split('\n')):
        if i: p.add_run().add_break()
        p.add_run(line)
c.save('out/Cover_letter.docx')
