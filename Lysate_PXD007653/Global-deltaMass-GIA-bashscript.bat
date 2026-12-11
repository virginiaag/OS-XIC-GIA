cls
set programFolder="%~1"
C:
cd %programFolder%

REM echo *** General options ***
set ext=exe
set klibrate=%programFolder%\klibrate.%ext%
set sanxot=%programFolder%\sanxot.%ext%
set sanxotsieve=%programFolder%\sanxotsieve.%ext%
set sanxotsqueezer=%programFolder%\sanxotsqueezer.%ext%
set sanxotgauss=%programFolder%\sanxotgauss.%ext%
set sanson=%programFolder%\sanson.%ext%
set aljamia=%programFolder%\aljamia.%ext%
set Cardenio=%programFolder%\Cardenio.%ext%

REM to control the number of CPU threads
REM CPU - HEX  - BINARY
REM 00 -- 1 ---- 0001
REM 01 -- 3 ---- 0011
REM 02 -- 7 ---- 0111
REM 03 -- F ---- 1111
REM 04 -- 1F --- 0001 1111
REM 05 -- 3F --- 0011 1111
REM 06 -- 7F --- 0111 1111
REM 07 -- FF --- 1111 1111
REM 08 -- 1FF -- 0001 1111 1111
REM 09 -- 3FF -- 0011 1111 1111
REM 10 -- 7FF -- 0111 1111 1111
REM 11 -- FFF -- 1111 1111 1111
REM 12 -- 1FFF - 0001 1111 1111 1111
REM 13 -- 3FFF - 0011 1111 1111 1111
REM 14 -- 7FFF - 0111 1111 1111 1111
REM 15 -- FFFF - 1111 1111 1111 1111



set BaseFolder="%~2"
set Data="%~3"
set Q2CRelationFile="%~4"
set RepFolder="%~5"

REM #######################################################

REM set aljamiaSData=%aljamia% -x"%Data%" -p"%BaseFolder%\woOuts\%%i\additional_data" -o"%%i_Scans_uncalibrated.xls" -as2p_inOUTs_uncalibrated -i"[pdm]:[charge]" -j"[Xs_%%i]" -k"[Vs_%%i]" -R1 -f"[Xs_%%i]!=0"
REM set aljamias2pRels=%aljamia% -x"%Data%" -p"%BaseFolder%\woOuts\%%i\additional_data" -o"%%i_s2p_Rels.xls" -as2p_Rels -i"[pdm]" -j"[pdm]:[charge]" -f"[q]!~TRYP_PIG" -R1
REM set aljamiap2qRels=%aljamia% -x"%Data%" -p"%BaseFolder%\woOuts\%%i\additional_data" -o"%%i_p2q_Rels.xls" -ap2q_Rels -i"[q]" -j"[pdm]" -f"[q]!~TRYP_PIG" -R1
REM set aljamiap2dRels=%aljamia% -x"%Data%" -p"%BaseFolder%\woOuts\%%i\additional_data" -o"%%i_p2d_Rels.xls" -ap2d_Rels -i"[d]" -j"[pdm]" -f"[q]!~P00761" -R1

REM set klibrate=%klibrate% -d"%BaseFolder%\woOuts\%%i\additional_data\%%i_Scans_uncalibrated.xls" -r"%BaseFolder%\woOuts\%%i\additional_data\%%i_s2p_Rels.xls" -p"%BaseFolder%\woOuts\%%i\data" -a%%i_s2p_inOUTs_calibrated -o"%%i_scan.xls" -g

REM set sanxots2p_in_outs=%sanxot% -a%%i_s2p_inOuts -p"%BaseFolder%\woOuts\%%i\data" -d"%%i_scan.xls" -r"%BaseFolder%\woOuts\%%i\additional_data\%%i_s2p_Rels.xls" -o"%%i_peptide.xls" -g
REM set sanxotp2q_in_outs=%sanxot% -a%%i_p2q_inOuts -p"%BaseFolder%\woOuts\%%i\data" -d"%%i_peptide.xls" -r"%BaseFolder%\woOuts\%%i\additional_data\%%i_p2q_Rels.xls" -o"%%i_protein.xls" -g
REM set sanxotq2c_in_outs=%sanxot% -a%%i_q2c_inOuts -p"%BaseFolder%\woOuts\%%i\data" -d"%%i_protein.xls" -r%Q2CRelationFile% -g
REM set sanxotq2A=%sanxot% -a%%i_q2A -p"%BaseFolder%\woOuts\%%i\data" -d"%%i_protein.xls" -C -V"%%i_q2c_inOuts_infoFile.txt" -f -g
REM set sanxotq_p2A=%sanxot% -a%%i_q_p2A -p"%BaseFolder%\woOuts\%%i\data" -d"%%i_p2q_inOuts_lowerNormV.tsv" -C -g

REM for %%i in (HFD12_1_1	HFD12_2_2	HFD12_4_3	HFD3_2_1	HFD3_3_2	HFD3_4_3	control2_1	control3_2	control4_3) do (
		REM if not exist %BaseFolder%\woOuts\%%i\additional_data md %BaseFolder%\woOuts\%%i\additional_data
		REM if not exist %BaseFolder%\woOuts\%%i\data md %BaseFolder%\woOuts\%%i\data
	REM start /affinity FFF "CALCULATION_%%i" cmd.exe /K "(%aljamiaSData% & %aljamias2pRels% & %aljamiap2qRels% & %aljamiap2dRels%)"
	REM )

REM for %%i in (HFD12_1_1	HFD12_2_2	HFD12_4_3	HFD3_2_1	HFD3_3_2	HFD3_4_3	control2_1	control3_2	control4_3) do (
		REM if not exist %BaseFolder%\woOuts\%%i\additional_data md %BaseFolder%\woOuts\%%i\additional_data
		REM if not exist %BaseFolder%\woOuts\%%i\data md %BaseFolder%\woOuts\%%i\data
	REM start /affinity FFF "CALCULATION_%%i" cmd.exe /K "(%sanxots2p_in_outs% & %sanxotp2q_in_outs% & %sanxotq2c_in_outs% & %sanxotq2A% & %sanxotq_p2A%)"
	REM )

REM set aljamiaq_pData=%aljamia% -x"%%i_p2q_inOuts_lowerNormV.tsv" -p"%BaseFolder%\woOuts\%%i\data" -o"%%i_q_p_Data.xls" -aq_p_Data -i "[idinf]" -j"[X'inf]" -k"[Vinf]" -F"[X'inf]!=0" -R1
REM set sanxotq_p2d_in_outs=%sanxot% -a%%i_q_p2d_inOuts -d"%%i_q_p_Data.xls" -p"%BaseFolder%\woOuts\%%i\data" -r"%BaseFolder%\woOuts\%%i\additional_data\%%i_p2d_Rels.xls" -g -o"%%i_q_d.xls"
REM set sanxotsieveq_pd=%sanxotsieve% -a%%i_q_p2dOuts -p"%BaseFolder%\woOuts\%%i\data" -d"%%i_q_p_Data.xls" -r"%BaseFolder%\woOuts\%%i\additional_data\%%i_p2d_Rels.xls" -f0.01 -V"%%i_q_p2d_inOuts_infoFile.txt"
REM set sanxotq_p2d_no_outs=%sanxot% -a%%i_q_p2d_noOuts -p"%BaseFolder%\woOuts\%%i\data" -d"%%i_q_p_Data.xls" -r"%BaseFolder%\woOuts\%%i\data\%%i_q_p2dOuts_tagged.tsv" -o"%%i_q_d.xls" -g -V"%%i_q_p2d_inOuts_infoFile.txt" -f --tags=!out
REM set aljamiaq_dData=%aljamia% -x"%%i_q_d.xls" -p"%BaseFolder%\woOuts\%%i\data" -o"%%i_q_d_Data.xls" -aq_d_Data -i"[idsup]" -j"[Xsup]" -k"[Vsup]" -F"[Xsup]!=0" -R1
REM set sanxotq_d2A=%sanxot% -a%%i_q_d2A -d"%%i_q_d_Data.xls" -p"%BaseFolder%\woOuts\%%i\data" -C -g

REM for %%i in (HFD12_1_1	HFD12_2_2	HFD12_4_3	HFD3_2_1	HFD3_3_2	HFD3_4_3	control2_1	control3_2	control4_3) do (
		REM if not exist %BaseFolder%\woOuts\%%i\additional_data md %BaseFolder%\woOuts\%%i\additional_data
		REM if not exist %BaseFolder%\woOuts\%%i\data md %BaseFolder%\woOuts\%%i\data
	REM start /affinity FFF "CALCULATION_%%i" cmd.exe /K "(%aljamiaq_pData% & %sanxotq_p2d_in_outs% & %sanxotsieveq_pd% & %sanxotq_p2d_no_outs% & %aljamiaq_dData% & %sanxotq_d2A%)"
	REM )

REM set cardenio_q=%cardenio% -a%%i_q -p%RepFolder% -t"%BaseFolder%\woOuts\tags-%%i_q.txt"
REM set sanxot_q2Q=%sanxot% -p%RepFolder% -d"%%i_q_newData.txt" -r"%%i_q_newRels.txt" -a%%i_q2Q_varN_inOuts -g  
REM set sanxot_Q2c=%sanxot% -p%RepFolder% -d"%%i_q2Q_varN_inOuts_higherLevel.tsv" -r%Q2CRelationFile% -a%%i_Q2c -g 
REM set sanxot_Q2A=%sanxot% -p%RepFolder% -d"%%i_q2Q_varN_inOuts_higherLevel.tsv" -C -a%%i_Q2A -g -f -V"%%i_Q2c_infoFile.txt"

REM for %%i in (HFD12 HFD3 control HFD) do (
		REM if not exist %BaseFolder%\woOuts\%RepFolder% md %BaseFolder%\woOuts\%RepFolder%
	REM start /affinity FFF "CALCULATION_%%i" cmd.exe /K "(%cardenio_q% & %sanxot_q2Q% & %sanxot_Q2c% & %sanxot_Q2A%)"
	REM )

REM set cardenio_q_d=%cardenio% -a%%i_q_d -p%RepFolder% -t"%BaseFolder%\woOuts\tags-%%i_q_d.txt"
REM set sanxotq_d2D=%sanxot% -p%RepFolder% -d"%%i_q_d_newData.txt" -r"%%i_q_d_newRels.txt" -a%%i_q_d2D_varN_inOuts -g 
REM set sanxotq_D2A=%sanxot% -p%RepFolder% -d"%%i_q_d2D_varN_inOuts_higherLevel.tsv" -C -a%%i_q_D2A -g

REM for %%i in (HFD12 HFD3 control HFD) do (
		REM if not exist %BaseFolder%\woOuts\%RepFolder% md %BaseFolder%\woOuts\%RepFolder%
	REM start /affinity FFF "CALCULATION_%%i" cmd.exe /K "(%cardenio_q_d% & %sanxotq_d2D% & %sanxotq_D2A%)"
	REM )

REM #############################################
REM REM REM HFD12/Control y HFD3/Control for averaged protein
REM set sanxotQ2C_inOuts=%sanxot% -p%RepFolder% -d"%%i-proteome_q.txt" -r%Q2CRelationFile% -a%%i_Q2c_varN_inOuts -gD 
REM set sanxotsieveQ2C=%sanxotsieve% -p%RepFolder% -d"%%i-proteome_q.txt" -r%Q2CRelationFile% -a%%i_Q2c_varN_NoOuts -f0.01 -V"%%i_Q2c_varN_inOuts_infoFile.txt" 
REM set sanxotQ2C_NoOuts=%sanxot% -p%RepFolder% -d"%%i-proteome_q.txt" -r"%%i_Q2c_varN_NoOuts_tagged.tsv" -a%%i_Q2c_varN_NoOuts -o"%%i_category.xls" -g -V"%%i_Q2c_varN_inOuts_infoFile.txt" -f --tags=!out
REM set sanxotC2A=%sanxot% -a%%i_C2A -p%RepFolder% -d"%%i_category.xls" -C -g
REM set sanxotQ2A=%sanxot% -a%%i_Q2A -p%RepFolder% -d"%%i-proteome_q.txt" -C -gf -V"%%i_Q2c_varN_inOuts_infoFile.txt"	
REM set sanxotSqueezer5=%sanxotSqueezer% -p%RepFolder% -asqueezer_%%i_C_noOuts5FDR -l"%%i_Q2c_varN_NoOuts_outStats.tsv" -u"%%i_C2A_outStats.tsv" -f0.05 -n5 
REM set sanson5=%sanson% -z"%%i_Q2A_outStats.tsv"  -r"%%i_Q2c_varN_NoOuts_tagged.tsv" -c"squeezer_%%i_C_noOuts5FDR_outList.tsv" -p%RepFolder% -gpng --mincolor=#3333FF --maxcolor=#FF0000 --nonparetoopacity=0.2 -a%%i_cats_5FDR
REM set sanxotgauss5=%sanxotgauss% -z"%%i_Q2A_outStats.tsv" -r%Q2CRelationFile% -c"squeezer_%%i_C_noOuts5FDR_outList.tsv" -p%RepFolder% -g

REM for %%i in (HFD12vsC HFD3vsC HFDvsC) do (
		REM if not exist %BaseFolder%\woOuts\%RepFolder% md %BaseFolder%\woOuts\%RepFolder%
	REM start /affinity 7FF "CALCULATION_%%i" cmd.exe /K "(%sanxotQ2C_inOuts% & %sanxotsieveQ2C% & %sanxotQ2C_NoOuts% & %sanxotC2A% &%sanxotQ2A% &%sanxotSqueezer5% &%sanson5%& %sanxotgauss5%)"
	REM )

REM REM REM HFD12vscontrol for averaged protein normalized PTM levels
REM set sanxotq_D2A=%sanxot% -a%%i_q_D2A -p%RepFolder% -d"%%i-proteome_q_d.txt" -C -g

REM REM for %%i in (HFD12vsC HFD3vsC HFDvsC) do (
		REM REM if not exist %BaseFolder%\woOuts\%RepFolder% md %BaseFolder%\woOuts\%RepFolder%
	REM REM start /affinity 7FF "CALCULATION_%%i" cmd.exe /K "(%sanxotq_D2A%)"
	REM REM )


 