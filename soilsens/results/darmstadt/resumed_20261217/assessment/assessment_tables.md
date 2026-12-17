# Complete thermal rerun

| experiment | case | end_h | theta_scenario | conductor_MAE_C | pipe_MAE_C | max_step_energy_defect_J_m |
| --- | --- | --- | --- | --- | --- | --- |
| SF_V_near_cable | SF_V_near_cable | 1224 | 0.0511206 | 10.62 | 2.65063 | 0.0135822 |
| SF_V_undisturbed | SF_V_undisturbed | 1224 | 0.121671 | 17.5184 | 4.30184 | 0.0114124 |
| SF_VI_near_cable | SF_VI_near_cable | 1224 | 0.0511206 | 3.14778 | 4.34819 | 0.0113665 |
| SF_VI_undisturbed | SF_VI_undisturbed | 1224 | 0.121671 | 10.1469 | 2.57353 | 0.0102473 |
| MF_IV_CL | fbf_CL_baseline | 935.833 | 0.26 | 3.55848 |  | 0.000346422 |
| MF_IV_EVU | fbf_EVU_baseline | 120 | 0.26 | 2.89859 |  | 5.75427e-05 |
| MF_IV_PV | fbf_PV_baseline | 120 | 0.26 | 3.13309 |  | 4.23212e-05 |
| MF_IV_CL | loam_CL_baseline | 935.833 | 0.293532 | 35.8861 |  | 0.00358656 |
| MF_IV_EVU | loam_EVU_baseline | 120 | 0.293532 | 29.192 |  | 0.000332704 |
| MF_IV_PV | loam_PV_baseline | 120 | 0.293532 | 15.7516 |  | 0.000221534 |
| MF_IV_CL | sand_CL_baseline | 935.833 | 0.117768 | 22.3711 |  | 0.00087139 |
| MF_IV_EVU | sand_EVU_baseline | 120 | 0.117768 | 3.13804 |  | 7.10525e-05 |
| MF_IV_PV | sand_PV_baseline | 120 | 0.117768 | 4.09688 |  | 9.21311e-05 |
| MF_IV_CL | silt_CL_baseline | 935.833 | 0.272583 | 11.33 |  | 0.000255853 |
| MF_IV_EVU | silt_EVU_baseline | 120 | 0.272583 | 4.87579 |  | 5.04907e-05 |
| MF_IV_PV | silt_PV_baseline | 120 | 0.272583 | 4.87652 |  | 1.84886e-05 |

# MF III separate windows

| run | bed | observable | window | window_complete | scored_end_h | completed_end_h | run_status | n | MAE | RMSE | bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| full_mfiii | sand | sheath_C | drying_24_648 | True | 648 | 840 | ok | 3716 | 20.7403 | 22.0337 | -20.7403 |
| full_mfiii | sand | theta_fraction | drying_24_648 | True | 648 | 840 | ok | 1155 | 0.066702 | 0.0761226 | 0.0666839 |
| full_mfiii | sand | sheath_C | post648_to840 | True | 840 | 840 | ok | 1149 | 22.4535 | 24.1824 | -22.4535 |
| full_mfiii | sand | theta_fraction | post648_to840 | True | 840 | 840 | ok | 319 | 0.0403947 | 0.0550542 | 0.0199332 |
| full_mfiii | sand | sheath_C | full_24_840 | True | 840 | 840 | ok | 4865 | 21.145 | 22.5596 | -21.145 |
| full_mfiii | sand | theta_fraction | full_24_840 | True | 840 | 840 | ok | 1474 | 0.0610087 | 0.072087 | 0.0565662 |
| full_mfiii | silt | sheath_C | drying_24_648 | True | 648 | 840 | ok | 3716 | 11.2142 | 11.2731 | -11.2142 |
| full_mfiii | silt | theta_fraction | drying_24_648 | True | 648 | 840 | ok | 1161 | 0.0128244 | 0.0166165 | 0.0125156 |
| full_mfiii | silt | sheath_C | post648_to840 | True | 840 | 840 | ok | 1149 | 11.8414 | 11.8522 | -11.8414 |
| full_mfiii | silt | theta_fraction | post648_to840 | True | 840 | 840 | ok | 368 | 0.0106713 | 0.01855 | 0.00854639 |
| full_mfiii | silt | sheath_C | full_24_840 | True | 840 | 840 | ok | 4865 | 11.3623 | 11.4125 | -11.3623 |
| full_mfiii | silt | theta_fraction | full_24_840 | True | 840 | 840 | ok | 1529 | 0.0123062 | 0.0171018 | 0.0115603 |
| full_mfiii | loam | sheath_C | drying_24_648 | True | 648 | 840 | ok | 3716 | 29.6934 | 29.7255 | -29.6934 |
| full_mfiii | loam | theta_fraction | drying_24_648 | True | 648 | 840 | ok | 1161 | 0.00390877 | 0.00496625 | -0.00118018 |
| full_mfiii | loam | sheath_C | post648_to840 | True | 840 | 840 | ok | 1149 | 30.5097 | 30.5149 | -30.5097 |
| full_mfiii | loam | theta_fraction | post648_to840 | True | 840 | 840 | ok | 368 | 0.014931 | 0.0152886 | 0.014931 |
| full_mfiii | loam | sheath_C | full_24_840 | True | 840 | 840 | ok | 4865 | 29.8862 | 29.9138 | -29.8862 |
| full_mfiii | loam | theta_fraction | full_24_840 | True | 840 | 840 | ok | 1529 | 0.0065616 | 0.00865935 | 0.00269746 |
| rain_only_mfiii_v2 | sand | sheath_C | drying_24_648 | True | 648 | 840 | ok | 3716 | 20.9224 | 22.2682 | -20.9224 |
| rain_only_mfiii_v2 | sand | theta_fraction | drying_24_648 | True | 648 | 840 | ok | 1155 | 0.0725851 | 0.0835693 | 0.0725671 |
| rain_only_mfiii_v2 | sand | sheath_C | post648_to840 | True | 840 | 840 | ok | 1149 | 24.0978 | 25.5022 | -24.0978 |
| rain_only_mfiii_v2 | sand | theta_fraction | post648_to840 | True | 840 | 840 | ok | 319 | 0.0842573 | 0.0910281 | 0.0842573 |
| rain_only_mfiii_v2 | sand | sheath_C | full_24_840 | True | 840 | 840 | ok | 4865 | 21.6723 | 23.0729 | -21.6723 |
| rain_only_mfiii_v2 | sand | theta_fraction | full_24_840 | True | 840 | 840 | ok | 1474 | 0.0751112 | 0.0852388 | 0.0750971 |
| rain_only_mfiii_v2 | silt | sheath_C | drying_24_648 | True | 648 | 840 | ok | 3716 | 11.2146 | 11.2736 | -11.2146 |
| rain_only_mfiii_v2 | silt | theta_fraction | drying_24_648 | True | 648 | 840 | ok | 1161 | 0.0130399 | 0.0169054 | 0.0127471 |
| rain_only_mfiii_v2 | silt | sheath_C | post648_to840 | True | 840 | 840 | ok | 1149 | 11.841 | 11.8518 | -11.841 |
| rain_only_mfiii_v2 | silt | theta_fraction | post648_to840 | True | 840 | 840 | ok | 368 | 0.0107111 | 0.0188709 | 0.0094896 |
| rain_only_mfiii_v2 | silt | sheath_C | full_24_840 | True | 840 | 840 | ok | 4865 | 11.3625 | 11.4128 | -11.3625 |
| rain_only_mfiii_v2 | silt | theta_fraction | full_24_840 | True | 840 | 840 | ok | 1529 | 0.0124794 | 0.0173988 | 0.0119631 |
| rain_only_mfiii_v2 | loam | sheath_C | drying_24_648 | True | 648 | 840 | ok | 3716 | 29.7298 | 29.7626 | -29.7298 |
| rain_only_mfiii_v2 | loam | theta_fraction | drying_24_648 | True | 648 | 840 | ok | 1161 | 0.00482688 | 0.00582365 | 3.13265e-05 |
| rain_only_mfiii_v2 | loam | sheath_C | post648_to840 | True | 840 | 840 | ok | 1149 | 30.6997 | 30.7045 | -30.6997 |
| rain_only_mfiii_v2 | loam | theta_fraction | post648_to840 | True | 840 | 840 | ok | 368 | 0.0233053 | 0.024028 | 0.0233053 |
| rain_only_mfiii_v2 | loam | sheath_C | full_24_840 | True | 840 | 840 | ok | 4865 | 29.9589 | 29.9877 | -29.9589 |
| rain_only_mfiii_v2 | loam | theta_fraction | full_24_840 | True | 840 | 840 | ok | 1529 | 0.00927428 | 0.0128338 | 0.00563292 |
| cass_electrical_mfiii | sand | sheath_C | drying_24_648 | False | 175 | 175 | failed | 902 | 12.6842 | 12.7492 | -12.6842 |
| cass_electrical_mfiii | sand | theta_fraction | drying_24_648 | False | 175 | 175 | failed | 224 | 0.00421811 | 0.00597571 | 0.00397872 |
| cass_electrical_mfiii | sand | sheath_C | post648_to840 | False | 175 | 175 | failed | 0 |  |  |  |
| cass_electrical_mfiii | sand | theta_fraction | post648_to840 | False | 175 | 175 | failed | 0 |  |  |  |
| cass_electrical_mfiii | sand | sheath_C | full_24_840 | False | 175 | 175 | failed | 902 | 12.6842 | 12.7492 | -12.6842 |
| cass_electrical_mfiii | sand | theta_fraction | full_24_840 | False | 175 | 175 | failed | 224 | 0.00421811 | 0.00597571 | 0.00397872 |
| cass_electrical_4mm | sand | sheath_C | drying_24_648 | True | 648 | 840 | ok | 3716 | 19.0373 | 19.795 | -19.0373 |
| cass_electrical_4mm | sand | theta_fraction | drying_24_648 | True | 648 | 840 | ok | 1155 | 0.0618017 | 0.0710961 | 0.0617588 |
| cass_electrical_4mm | sand | sheath_C | post648_to840 | True | 840 | 840 | ok | 1149 | 15.855 | 18.5726 | -15.855 |
| cass_electrical_4mm | sand | theta_fraction | post648_to840 | True | 840 | 840 | ok | 319 | 0.0430376 | 0.0530502 | 0.0123611 |
| cass_electrical_4mm | sand | sheath_C | full_24_840 | True | 840 | 840 | ok | 4865 | 18.2857 | 19.5132 | -18.2857 |
| cass_electrical_4mm | sand | theta_fraction | full_24_840 | True | 840 | 840 | ok | 1474 | 0.0577408 | 0.0676003 | 0.0510683 |
| full_mfiii_sand_4mm | sand | sheath_C | drying_24_648 | True | 648 | 840 | ok | 3716 | 20.7369 | 22.0302 | -20.7369 |
| full_mfiii_sand_4mm | sand | theta_fraction | drying_24_648 | True | 648 | 840 | ok | 1155 | 0.0667338 | 0.0761556 | 0.0667157 |
| full_mfiii_sand_4mm | sand | sheath_C | post648_to840 | True | 840 | 840 | ok | 1149 | 22.449 | 24.1782 | -22.449 |
| full_mfiii_sand_4mm | sand | theta_fraction | post648_to840 | True | 840 | 840 | ok | 319 | 0.0403735 | 0.0550745 | 0.0199949 |
| full_mfiii_sand_4mm | sand | sheath_C | full_24_840 | True | 840 | 840 | ok | 4865 | 21.1412 | 22.5559 | -21.1412 |
| full_mfiii_sand_4mm | sand | theta_fraction | full_24_840 | True | 840 | 840 | ok | 1474 | 0.061029 | 0.0721177 | 0.0566045 |

# Locked-temperature hydraulic controls

| mode | status | end_h | dt_h | drying_drop | theta_end | moisture_MAE | water_mass_max_m3_m | water_local_max_m3_m | energy_max_J_m | thermostat_net_J_m | liquid_in_m3_m | vapour_in_m3_m | balance_in_m3_m |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| baseline | ok_recovered_trajectory | 648 | 1 | 0.0791858 | 0.0330994 | 0.0557135 | 1.54099e-13 |  |  |  |  |  |  |
| balanced | ok | 648 | 1 | 0.0698809 | 0.0424044 | 0.0612554 | 2.44249e-14 | 3.23059e-15 | 5.12227e-09 | 2.23249e+08 | 9.2479e-05 | -0.000293206 | -3.54857e-08 |
| head_boundary | ok | 648 | 1 | 0.0791896 | 0.0330957 | 0.0557038 | 3.31568e-13 | 2.30429e-14 | 5.12227e-09 | 2.2147e+08 | -4.27408e-06 | -0.000223251 | 0 |
| no_gravity | ok | 648 | 1 | 0.10168 | 0.0106053 | 0.0457036 | 7.99361e-15 | 2.75904e-15 | 5.52973e-09 | 2.23817e+08 | 2.0734e-05 | -0.000312886 | 0 |
| retention_mualem | ok | 648 | 1 | 0.0794268 | 0.0328585 | 0.0556529 | 1.54987e-13 | 5.73842e-15 | 5.70435e-09 | 2.21679e+08 | -3.70227e-06 | -0.000224504 | 0 |
| beta1_no_liquid | ok | 648 | 1 | -0.00286743 | 0.115153 | 0.0816443 | 2.66454e-15 | 4.34284e-16 | 4.88944e-09 | 2.2437e+08 | -1.32159e-13 | 8.31472e-06 | 0 |
| cass_0p01 | ok | 648 | 1 | 0.110536 | 0.00174954 | 0.0136325 | 1.46549e-14 | 1.53037e-15 | 5.58794e-09 | 2.20276e+08 | 3.58007e-05 | -0.000353421 | 0 |
| thermal_liquid | ok | 648 | 1 | 0.0977798 | 0.0145055 | 0.0499834 | 1.57208e-13 | 1.54496e-14 | 5.58794e-09 | 2.21477e+08 | 2.69178e-05 | -0.000307863 | 0 |
| beta0 | ok | 648 | 1 | 0.00623378 | 0.106051 | 0.0700114 | 4.94229e-10 | 1.59299e-12 | 6.0536e-09 | 2.22936e+08 | -1.78377e-05 | 3.35789e-10 | 0 |
| beta1 | ok | 648 | 1 | 0.00962774 | 0.102658 | 0.0680096 | 3.46116e-10 | 1.05121e-12 | 4.5402e-09 | 2.227e+08 | -0.000120037 | 9.2447e-05 | 0 |
| no_vapour | ok | 648 | 1 | 0.00622386 | 0.106061 | 0.0700179 | 4.91425e-10 | 1.59289e-12 | 4.33647e-09 | 2.22843e+08 | -1.78862e-05 | 3.30305e-27 | 0 |
