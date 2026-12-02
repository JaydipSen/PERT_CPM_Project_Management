# PERT/CPM Project Management Interactive Laboratory

An interactive Streamlit application for project scheduling, PERT three-point estimation, Critical Path Method (CPM), activity-on-node networks, Gantt charts, float analysis, schedule-risk simulation, and project analytics.

## Features
- Editable activities, descriptions, predecessor links, three-point durations, and direct costs
- Built-in illustrative project dataset and custom project entry
- PERT expected, most-likely, or optimistic/pessimistic midpoint duration basis
- Validation for duplicate IDs, missing predecessors, invalid estimates, self-dependencies, and cycles
- CPM forward/backward passes: ES, EF, LS, LF, total float, and free float
- Critical path and near-critical activity identification
- Interactive activity-on-node network diagram
- Early-start and late-start Gantt charts
- Float, duration, cost, and variance visualizations
- PERT variance and standard-deviation calculations
- Monte Carlo completion-time simulation using beta-PERT activity durations
- Deadline probability and percentile estimates
- CSV export for input data, schedule, and simulation results
- Learning notes and knowledge check

## Project files
```text
PERT-CPM-Project-Management-Streamlit/
├── app.py
├── requirements.txt
├── README.md
├── PERT_CPM_Project_Documentation.docx
├── GitHub_Description.txt
└── GitHub_Topics.txt
```

## Run locally
Python 3.9 or later is recommended.
```bash
git clone https://github.com/<your-username>/PERT-CPM-Project-Management-Streamlit.git
cd PERT-CPM-Project-Management-Streamlit
python -m venv .venv
```
Activate the environment:
- Windows: `.venv\\Scripts\\activate`
- macOS/Linux: `source .venv/bin/activate`

Then install and run:
```bash
pip install -r requirements.txt
streamlit run app.py
```
Open the URL printed in the terminal, usually `http://localhost:8501`.

## How to use
1. Select the illustrative dataset or custom activities.
2. Edit the activity table in the main page.
3. Enter predecessor IDs as comma-separated values; leave blank for start activities.
4. Enter optimistic (a), most likely (m), and pessimistic (b) estimates with `a <= m <= b`.
5. Select the duration basis for CPM calculations.
6. Explore dashboard, network, Gantt, CPM calculations, and analytics.
7. Enable Monte Carlo simulation and specify run count and deadline buffer.
8. Download schedule or simulation results as CSV.

## Mathematical model

PERT expected duration and variance:
```text
te = (a + 4m + b) / 6
variance = ((b - a) / 6)^2
```

CPM forward pass:
```text
ES(i) = max(EF(j) for each predecessor j); ES = 0 if no predecessors
EF(i) = ES(i) + duration(i)
```

CPM backward pass:
```text
LF(i) = min(LS(k) for each immediate successor k)
LS(i) = LF(i) - duration(i)
Total Float(i) = LS(i) - ES(i)
Free Float(i) = min(ES(k) for successors k) - EF(i)
```
An activity with zero total float is critical under the selected durations and network logic. More than one critical path may exist.

## Monte Carlo assumptions
The optional simulation samples each activity from an independent beta-PERT distribution bounded by optimistic and pessimistic estimates, using conventional lambda = 4. The precedence network is rescheduled on each simulation, allowing the critical path to change. The output is an approximation, not a guarantee. Correlated risks, resource constraints, work calendars, leads/lags, and external disruptions are not modelled.

## Limitations
- Use one consistent time unit for all durations (days, weeks, etc.).
- The precedence network must be acyclic.
- Resource leveling and resource-constrained scheduling are not implemented.
- Work calendars, date constraints, leads/lags, split activities, and resource assignments are not currently supported.
- Critical-path enumeration is capped at 30 paths for responsiveness.
- Monte Carlo results depend on assumptions, input estimates, and number of runs.

## Deploy on Streamlit Community Cloud
1. Push the project to GitHub.
2. In Streamlit Community Cloud, choose **Create app**.
3. Select the repository, branch, and `app.py` as the main file.
4. Deploy; dependencies are installed from `requirements.txt`.

## GitHub description
Interactive Streamlit app for PERT and CPM project scheduling with editable activity networks, critical path analysis, Gantt charts, float calculations, PERT estimates, and Monte Carlo schedule-risk simulation.

## Suggested GitHub topics
`pert`, `cpm`, `project-management`, `critical-path-method`, `streamlit`, `python`, `project-scheduling`, `monte-carlo-simulation`, `gantt-chart`, `operations-research`

## References
- Project Management Institute, *A Guide to the Project Management Body of Knowledge (PMBOK Guide)*. Consult the edition used by your course or organization.
- Moder, J. J., Phillips, C. R., & Davis, E. W., *Project Management with CPM, PERT and Precedence Diagramming*.

## Disclaimer
This is an educational planning and analysis tool, not a substitute for a validated enterprise scheduling system or professional project-controls review.
