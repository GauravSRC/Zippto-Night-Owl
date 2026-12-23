# Free night delivery · intent to treat

42,000 assigned users, including nonbuyers. Both groups could order at night. The experiment varies only the night fee.
50:50 allocation check p = 0.3389 (flag below 0.01). Balance warnings at |SMD| ≥ 0.10 = 0. Night fee exceptions = 0.
These checks cannot establish that assignment was flawless.

| Outcome | Free delivery | Control | Difference [95% CI] | Raw p | Holm p |
|---|---:|---:|---:|---:|---:|
| night_orders | 0.74671 | 0.65013 | 0.09658 [0.06696, 0.12619] | 1.644e-10 | 4.931e-10 |
| night_variable_contribution | 25.70806 | 38.44217 | -12.73411 [-14.34684, -11.12138] | 5.048e-54 | 2.019e-53 |
| converted | 0.21528 | 0.21175 | 0.35310 [-0.43070, 1.13690] | 0.3773 | 0.7546 |
| night_aov | 475.53594 | 474.54272 | 0.99322 [-4.20646, 6.19290] | 0.7081 | 0.7546 |
| night_sensitivity_variable | 18.21654 | 31.86086 | -13.64432 [-15.38375, -11.90489] | 2.437e-53 | Exploratory |

Arm conversion estimates are proportions and conversion differences are percentage points. AOV uses gross INR per order. Count and contribution use all assigned users. Sensitivity uses full cash refunds.

Night frequency changed by 14.85% (customer bootstrap 95% interval 10.14% to 19.61%). The estimated variable contribution difference was INR -12.73 per assigned user.
Conversion changed by +0.353 percentage points. Gross AOV changed by INR +0.99 and can reflect changes in who purchases.
See effects.csv for denominators, raw and adjusted tests, and relative intervals. See bridge.md for operating contribution after shared fixed costs. Allocated costs do not measure causal expense.
