const path = require("path");
const pptxgen = require("pptxgenjs");
const OUT = path.join(__dirname, "..", "slides", "ER_Simulation_Presentation.pptx");
const IMG = path.join(__dirname, "..", "figures") + path.sep;

const THEME = {
  name: "ER Simulation",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: { dk1: "1F2A30", lt1: "FFFFFF", dk2: "1F2A30", lt2: "F1EFEA",
            accent1: "B3361B", accent2: "2F5D7C", accent3: "6B7686", accent4: "E8A87C", accent5: "C9C2B2", accent6: "0F766E",
            hlink: "2F5D7C", folHlink: "6B7686" },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "SENG 331 – ER Simulation";
const C = {
  text1: THEME.colors.dk1,
  background1: THEME.colors.lt1,
  accent1: THEME.colors.accent1,
  accent2: THEME.colors.accent2,
  accent3: THEME.colors.accent3,
  accent4: THEME.colors.accent4,
};

pres.defineSlideMaster({
  title: "COVER", background: { color: C.text1 },
  objects: [],
  slideNumber: undefined,
});
pres.defineSlideMaster({
  title: "CONTENT", background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.7, y: 0.45, w: 11.9, h: 1.0, fontSize: 32, bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "SENG 331 · ER simulation", options: { x: 0.7, y: 6.95, w: 6, h: 0.3, fontSize: 11, color: C.accent3, margin: 0, isTextBox: true } } },
  ],
  slideNumber: { x: 11.9, y: 6.95, w: 0.7, h: 0.3, fontSize: 11, color: C.accent3, align: "right" },
});

const body = (t, o) => ({ text: t, options: Object.assign({ fontSize: 16, color: C.text1, breakLine: true, paraSpaceAfter: 10 }, o || {}) });
const hdr = (cells) => cells.map(t => ({ text: t, options: { bold: true, fontSize: 13, color: C.text1, border: [{ type: "none" }, { type: "none" }, { pt: 1.5, color: "1F2A30" }, { type: "none" }], valign: "middle" } }));
const row = (cells, o) => cells.map(t => ({ text: t, options: Object.assign({ fontSize: 15, color: C.text1, border: [{ type: "none" }, { type: "none" }, { pt: 0.75, color: "C9C2B2" }, { type: "none" }], valign: "middle" }, o || {}) }));

// ---- 1 cover
let s = pres.addSlide({ masterName: "COVER" });
s.addText("SENG 331 · Discrete-Event Simulation · Term Project", { x: 0.9, y: 1.2, w: 11.5, h: 0.4, fontSize: 14, bold: true, color: C.accent4, margin: 0, isTextBox: true });
s.addText("Emergency room with triage and limited beds", { x: 0.9, y: 1.9, w: 11.0, h: 2.6, fontSize: 54, bold: true, fontFace: "Cambria", color: C.background1, valign: "top", margin: 0, isTextBox: true });
s.addText("Discrete-event simulation with SimPy — Project 1", { x: 0.9, y: 4.7, w: 11.0, h: 0.6, fontSize: 22, color: "C9C2B2", margin: 0, isTextBox: true });
s.addText("Yusuf Buğra Yaman (260201312) · Zeynep Sude Develi (230204049) · Ahmet Talha Akyol (230201006)", { x: 0.9, y: 6.6, w: 11.0, h: 0.4, fontSize: 14, color: "C9C2B2", margin: 0, isTextBox: true });
s.addNotes("Introduce the group and the project. Order: problem, event graph, model, results, extension, animation.\nGrubu ve projeyi tanıtın.");

// ---- 2 problem
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("Where does the patient go?", { placeholder: "title" });
s.addText([
  body("A patient arrives, is seen by one triage nurse, then waits until one of 6 treatment rooms is free. Severity (low / medium / high) changes only the treatment time. Both queues are FCFS."),
  body("Mean treatment time is 0.5·15 + 0.3·25 + 0.2·45 = 24 min. With one arrival every 3 min, the nurse load is 4/3, above 1. The bottleneck is triage, not the rooms."),
  body("So we simulate one 8-hour shift (480 min), starting empty.", { color: "6B7686", breakLine: false }),
], { x: 0.7, y: 1.7, w: 5.7, h: 4.8, valign: "top", margin: 0, isTextBox: true });
s.addTable([
  hdr(["Input", "Distribution"]),
  row(["Interarrival time", "Exp, mean 3 min"]),
  row(["Severity (L / M / H)", "0.5 / 0.3 / 0.2"]),
  row(["Triage time", "Tri(2, 4, 6)"]),
  row(["Treatment – low", "N(15, 3)"]),
  row(["Treatment – medium", "N(25, 5)"]),
  row(["Treatment – high", "N(45, 8)"]),
], { x: 7.1, y: 1.8, w: 5.5, colW: [3.0, 2.5], rowH: 0.55, margin: [0, 0.1, 0, 0] });
s.addNotes("We checked the load first: nurse rho = 4/3 > 1, so we use a terminating simulation.\nÖnce yük analizi: hemşire rho 4/3, bu yüzden terminating simülasyon.");

// ---- 3 event graph
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("Seven events, two conditional loops", { placeholder: "title" });
s.addImage({ path: IMG + "event_graph.png", x: 0.9, y: 1.7, w: 11.5, h: 5.06, altText: "Event graph: Run, Arrive, Start Triage, End Triage, Start Treatment, End Treatment, End" });
s.addNotes("Dashed arrows are conditional edges. End Triage and End Treatment start the next patient from the queue with zero delay.\nKesikli oklar koşullu kenar.");

// ---- 4 model
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("Four design decisions and two checks", { placeholder: "title" });
const items = [
  ["1", "Terminating, 480 min.", " Load is above 1, so a steady-state mean makes no sense."],
  ["2", "Two FCFS queues.", " simpy.Resource for the nurse and for the rooms."],
  ["3", "Common random numbers.", " Four independent streams; every scenario sees the same patients."],
  ["4", "Step functions.", " We record Q(t) and B(t) and get averages by integration."],
];
items.forEach((it, i) => {
  const y = 1.7 + i * 1.2;
  s.addText(it[0], { x: 0.7, y, w: 0.7, h: 0.9, fontSize: 36, bold: true, fontFace: "Cambria", color: C.accent1, valign: "top", margin: 0, isTextBox: true });
  s.addText([{ text: it[1], options: { bold: true } }, { text: it[2] }], { x: 1.5, y, w: 5.2, h: 1.0, fontSize: 16, color: C.text1, valign: "top", margin: 0, isTextBox: true });
});
s.addText("Validation", { x: 7.6, y: 1.7, w: 5.0, h: 0.5, fontSize: 24, bold: true, fontFace: "Cambria", color: C.text1, margin: 0, isTextBox: true });
s.addText([
  body("The area under N(t) equals the sum of the patients' times in system: 15,859.78 = 15,859.78. The same holds for the queues."),
  body("With mean interarrival 6 min, triage is an M/G/1 queue. Theory gives 4.167 min; a long run gives 4.205 ± 0.059 min.", { breakLine: false }),
], { x: 7.6, y: 2.3, w: 5.0, h: 3.6, valign: "top", margin: 0, isTextBox: true });
s.addNotes("CRN: each random source has its own stream, so 4 rooms and 8 rooms see the same patient flow.\nHer kaynak ayrı akış, senaryolar aynı hastaları görür.");

// ---- 5 results
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("The triage queue keeps growing during the shift", { placeholder: "title" });
s.addImage({ path: IMG + "single_run_plots.png", x: 0.7, y: 1.6, w: 6.6, h: 4.714, altText: "Q(t), B(t) and N(t) plots of one run" });
s.addTable([
  hdr(["Measure", "Mean ± half-width"]),
  row(["Triage delay", "62.4 ± 1.8 min"]),
  row(["Room-queue delay", "8.4 ± 0.7 min"]),
  row(["Time in system", "93.0 ± 1.8 min"]),
  row(["Waiting over 30 min", "82.1 ± 1.0 %"]),
  row(["Nurse utilization", "99 %"]),
  row(["Room utilization", "92 %"]),
], { x: 7.7, y: 1.7, w: 4.9, colW: [2.5, 2.4], rowH: 0.5, margin: [0, 0.1, 0, 0] });
s.addText("6 rooms, interarrival 3 min. 331 replications, 95% confidence. About 52 patients are still in the system at the end of the shift.", { x: 7.7, y: 5.4, w: 4.9, h: 1.0, fontSize: 13, color: "6B7686", valign: "top", margin: 0, isTextBox: true });
s.addNotes("Plots are one run (seed 42). The table is the mean of 331 replications.\nGrafikler tek koşu, tablo 331 replikasyon ortalaması.");

// ---- 6 replications
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("10 replications were not enough, we needed 331", { placeholder: "title" });
s.addTable([
  hdr(["Mean delay (min)", "Pilot (n = 10)", "Final (n = 331)"]),
  row(["Triage queue", "64.3 ± 13.2", "62.4 ± 1.8"]),
  row(["Room queue", "6.2 ± 4.4", "8.4 ± 0.7"]),
], { x: 0.7, y: 1.8, w: 6.2, colW: [2.4, 1.9, 1.9], rowH: 0.6, margin: [0, 0.1, 0, 0] });
s.addText("95% confidence, with the half-width of the interval.", { x: 0.7, y: 3.9, w: 6.2, h: 0.4, fontSize: 13, color: "6B7686", margin: 0, isTextBox: true });
s.addText([
  body("Target half-width β = 2 min. From the pilot variance and the t distribution we need 331 replications for triage and 39 for the room queue."),
  body("Both queues must meet β, so we take the larger number. After 331 runs we re-estimated the variance and the target holds.", { breakLine: false }),
], { x: 7.5, y: 1.8, w: 5.1, h: 4.5, valign: "top", margin: 0, isTextBox: true });
s.addNotes("Rule: smallest n with t(n-1, 1-alpha/2) * sqrt(S2/n) <= beta. Triage delay varies a lot because the queue keeps growing.\nTriyaj gecikmesi çok değişken.");

// ---- 7 factors
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("Adding rooms does not fix triage", { placeholder: "title" });
s.addTable([
  hdr(["Interarrival", "Rooms", "Triage delay", "Room delay", "Time in system", "Over 30 min"]),
  row(["6 min", "4", "3.8", "19.1", "49.8", "32.2 %"]),
  row(["6 min", "8", "3.8", "0.03", "31.5", "0.2 %"]),
  row(["3 min", "4", "62.4", "71.5", "136.5", "91.4 %"]),
  row(["3 min", "8", "62.4", "0.2", "86.8", "78.9 %"]),
], { x: 0.7, y: 1.7, w: 11.9, colW: [2.2, 1.4, 2.0, 2.0, 2.3, 2.0], rowH: 0.55, margin: [0, 0.1, 0, 0] });
s.addText("Times in minutes, mean of 331 replications with the same seeds (CRN).", { x: 0.7, y: 4.6, w: 11.9, h: 0.4, fontSize: 13, color: "6B7686", margin: 0, isTextBox: true });
s.addText("Arrival rate is the strongest factor. The number of rooms does not change the triage delay at all; it only removes the room queue. With 3-min arrivals, even 8 rooms leave 79% of patients waiting over 30 min.", { x: 0.7, y: 5.2, w: 11.9, h: 1.3, fontSize: 16, color: C.text1, valign: "top", margin: 0, isTextBox: true });
s.addNotes("All paired differences are significant at 95%. The room effect on triage is exactly zero because triage comes before the rooms.\nTriyaj odalardan önce olduğu için oda etkisi sıfır.");

// ---- 8 v2
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("Beds and doctors as separate resources", { placeholder: "title" });
s.addImage({ path: IMG + "heatmap_beds_doctors.png", x: 0.9, y: 1.6, w: 11.5, h: 4.246, altText: "Average wait after triage by number of beds and doctors, 1 and 2 nurses" });
s.addText("If beds or doctors are too few, adding the other one does not reduce the wait. \"More beds, fewer doctors\" is a bad trade: patients lie in bed waiting for a doctor.", { x: 0.9, y: 6.0, w: 11.5, h: 0.8, fontSize: 15, color: C.text1, valign: "top", margin: 0, isTextBox: true });
s.addNotes("Heat map: mean wait after triage in minutes. Left 1 nurse, right 2 nurses. With 6 beds, 6 doctors, 1 nurse it matches the original model exactly.\nOrijinal modelle birebir aynı.");

// ---- 9 animation
s = pres.addSlide({ masterName: "CONTENT" });
s.addText("2D animation of the first 4 hours", { placeholder: "title" });
s.addImage({ path: IMG + "er_animation.gif", x: 2.17, y: 1.6, w: 9.0, h: 3.6, altText: "Animation of the triage queue, nurse, holding queue and treatment rooms" });
s.addText("Green is low, orange is medium, red is high severity. The queue on the left grows while the rooms stay full.", { x: 2.17, y: 5.5, w: 9.0, h: 0.8, fontSize: 15, color: "6B7686", valign: "top", margin: 0, isTextBox: true });
s.addNotes("For a live demo, run the animation cell in the notebook.\nCanlı demoda notebook'taki animasyon hücresini çalıştırın.");

// ---- 10 conclusion
s = pres.addSlide({ masterName: "COVER" });
s.addText("Conclusion", { x: 0.9, y: 0.9, w: 11, h: 0.4, fontSize: 14, bold: true, color: C.accent4, margin: 0, isTextBox: true });
s.addText("With these inputs, triage is the bottleneck, not the rooms", { x: 0.9, y: 1.5, w: 11.3, h: 2.0, fontSize: 42, bold: true, fontFace: "Cambria", color: C.background1, valign: "top", margin: 0, isTextBox: true });
s.addText([
  { text: "With 3-min arrivals the nurse is 99% busy and the mean triage delay is 62 min.", options: { breakLine: true, paraSpaceAfter: 12 } },
  { text: "More rooms only fix the room queue. A second nurse cuts triage to 1.4 min, but then beds and doctors must grow too." },
], { x: 0.9, y: 3.9, w: 10.6, h: 1.9, fontSize: 20, color: "E6E2D8", valign: "top", margin: 0, isTextBox: true });
s.addText("Thank you. Questions?", { x: 0.9, y: 6.4, w: 8, h: 0.5, fontSize: 18, color: "C9C2B2", margin: 0, isTextBox: true });
s.addNotes("Second-nurse result is in the v2 notebook: 2 nurses, 10 beds, 10 doctors, nobody waits over 30 min.\nİkinci hemşire sonucu v2 notebook'unda.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  console.log("ok:", OUT);
})();
