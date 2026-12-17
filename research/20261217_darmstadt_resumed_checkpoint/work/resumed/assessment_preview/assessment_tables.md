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

| run | bed | observable | window | completed_end_h | run_status | n | MAE | RMSE | bias |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| full_mfiii | sand | sheath_C | drying_24_648 | 840 | ok | 3716 | 20.7403 | 22.0337 | -20.7403 |
| full_mfiii | sand | theta_fraction | drying_24_648 | 840 | ok | 1155 | 0.066702 | 0.0761226 | 0.0666839 |
| full_mfiii | sand | sheath_C | post648_to840 | 840 | ok | 1149 | 22.4535 | 24.1824 | -22.4535 |
| full_mfiii | sand | theta_fraction | post648_to840 | 840 | ok | 319 | 0.0403947 | 0.0550542 | 0.0199332 |
| full_mfiii | sand | sheath_C | full_24_840 | 840 | ok | 4865 | 21.145 | 22.5596 | -21.145 |
| full_mfiii | sand | theta_fraction | full_24_840 | 840 | ok | 1474 | 0.0610087 | 0.072087 | 0.0565662 |
| full_mfiii | silt | sheath_C | drying_24_648 | 840 | ok | 3716 | 11.2142 | 11.2731 | -11.2142 |
| full_mfiii | silt | theta_fraction | drying_24_648 | 840 | ok | 1161 | 0.0128244 | 0.0166165 | 0.0125156 |
| full_mfiii | silt | sheath_C | post648_to840 | 840 | ok | 1149 | 11.8414 | 11.8522 | -11.8414 |
| full_mfiii | silt | theta_fraction | post648_to840 | 840 | ok | 368 | 0.0106713 | 0.01855 | 0.00854639 |
| full_mfiii | silt | sheath_C | full_24_840 | 840 | ok | 4865 | 11.3623 | 11.4125 | -11.3623 |
| full_mfiii | silt | theta_fraction | full_24_840 | 840 | ok | 1529 | 0.0123062 | 0.0171018 | 0.0115603 |
| full_mfiii | loam | sheath_C | drying_24_648 | 840 | ok | 3716 | 29.6934 | 29.7255 | -29.6934 |
| full_mfiii | loam | theta_fraction | drying_24_648 | 840 | ok | 1161 | 0.00390877 | 0.00496625 | -0.00118018 |
| full_mfiii | loam | sheath_C | post648_to840 | 840 | ok | 1149 | 30.5097 | 30.5149 | -30.5097 |
| full_mfiii | loam | theta_fraction | post648_to840 | 840 | ok | 368 | 0.014931 | 0.0152886 | 0.014931 |
| full_mfiii | loam | sheath_C | full_24_840 | 840 | ok | 4865 | 29.8862 | 29.9138 | -29.8862 |
| full_mfiii | loam | theta_fraction | full_24_840 | 840 | ok | 1529 | 0.0065616 | 0.00865935 | 0.00269746 |
| rain_only_mfiii_v2 | sand | sheath_C | drying_24_648 | 840 | ok | 3716 | 20.9224 | 22.2682 | -20.9224 |
| rain_only_mfiii_v2 | sand | theta_fraction | drying_24_648 | 840 | ok | 1155 | 0.0725851 | 0.0835693 | 0.0725671 |
| rain_only_mfiii_v2 | sand | sheath_C | post648_to840 | 840 | ok | 1149 | 24.0978 | 25.5022 | -24.0978 |
| rain_only_mfiii_v2 | sand | theta_fraction | post648_to840 | 840 | ok | 319 | 0.0842573 | 0.0910281 | 0.0842573 |
| rain_only_mfiii_v2 | sand | sheath_C | full_24_840 | 840 | ok | 4865 | 21.6723 | 23.0729 | -21.6723 |
| rain_only_mfiii_v2 | sand | theta_fraction | full_24_840 | 840 | ok | 1474 | 0.0751112 | 0.0852388 | 0.0750971 |

# Locked-temperature hydraulic controls

| mode | status | end_h | dt_h | drying_drop | theta_end | moisture_MAE | water_mass_max_m3_m | water_local_max_m3_m | energy_max_J_m | thermostat_net_J_m | liquid_in_m3_m | vapour_in_m3_m | balance_in_m3_m |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| baseline | ok_recovered_trajectory | 648 | 1 | 0.0791858 | 0.0330994 | 0.0557135 | 1.54099e-13 |  |  |  |  |  |  |
