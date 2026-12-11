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
set RepFolder="%~4"

REM #######################################################-f!("[Masterprotein]~~TRYP_PIG" || "[Xp_%%i]==0") esto finalmente no se usó 

REM set aljamiaSData=%aljamia% -x"%Data%" -p"%BaseFolder%\%%i\additional_data" -o"%%i_s_uncalibrated.xls" -as2p_inOUTs_uncalibrated -i"[ion]" -j"[Xs_%%i]" -k"[Vs_%%i]" -f"[Xs_%%i]!=0" -R1
REM set aljamias2pRels=%aljamia% -x"%Data%" -p"%BaseFolder%\%%i\additional_data" -o"%%i_s2p_Rels.xls" -as2p_Rels -i"[pdm]" -j"[ion]" -R1
REM set aljamiap2qRels=%aljamia% -x"%Data%" -p"%BaseFolder%\%%i\additional_data" -o"%%i_p2q_Rels.xls" -ap2q_Rels -i"[q]" -j"[pdm]" -f"[q]!~P00761" -R1
REM set aljamiaq2cRels=%aljamia% -x"%Data%" -p"%BaseFolder%" -o"q2c_Rels.xls" -aq2c_Rels -i"[especie]" -j"[q]" -k"[especie]" -f"[q]!~P00761" -R1
REM set klibrate=%klibrate% -d"%BaseFolder%\%%i\additional_data\%%i_s_uncalibrated.xls" -r"%BaseFolder%\%%i\additional_data\%%i_s2p_Rels.xls" -p"%BaseFolder%\%%i\data" -a%%i_s2p_inOUTs_calibrated -o"%%i_s.xls" -g

REM for %%i in (H_1	H_2	H_3	L_1	L_2	L_3) do (
		REM if not exist %BaseFolder%\%%i\additional_data md %BaseFolder%\%%i\additional_data
		REM if not exist %BaseFolder%\%%i\data md %BaseFolder%\%%i\data
	REM start /affinity 7FF "CALCULATION_%%i" cmd.exe /K "(%aljamiaSData% & %aljamias2pRels% &%aljamiaq2cRels% & %aljamiap2qRels% & %klibrate%)"
	REM )

REM set sanxots2p_in_outs=%sanxot% -a%%i_s2p_inOuts -p"%BaseFolder%\%%i\data" -d"%%i_s.xls" -r"%BaseFolder%\%%i\additional_data\%%i_s2p_Rels.xls" -o"%%i_p.xls" -g	
REM set sanxotp2q_in_outs=%sanxot% -a%%i_p2q_inOuts -p"%BaseFolder%\%%i\data" -d"%%i_p.xls" -r"%BaseFolder%\%%i\additional_data\%%i_p2q_Rels.xls" -o"%%i_q.xls" -g
REM set sanxotq2c_in_outs=%sanxot% -a%%i_q2c_inOuts -p"%BaseFolder%\%%i\data" -d"%%i_q.xls" -r"%BaseFolder%\q2c_Rels.xls" -g
REM set sanxotq2A=%sanxot% -a%%i_q2A -p"%BaseFolder%\%%i\data" -d"%%i_q.xls" -r"%BaseFolder%\q2c_Rels.xls" -V"%%i_q2c_inOuts_infoFile.txt" -f -g --tags=!ecoli

REM for %%i in (H_1	H_2	H_3	L_1	L_2	L_3) do (
		REM if not exist %BaseFolder%\%%i\additional_data md %BaseFolder%\%%i\additional_data
		REM if not exist %BaseFolder%\%%i\data md %BaseFolder%\%%i\data
	REM start /affinity 7FF "CALCULATION_%%i" cmd.exe /K "(%sanxots2p_in_outs% & %sanxotp2q_in_outs% & %sanxotq2c_in_outs% & %sanxotq2A%)"
	REM )

REM set aljamiaQ2ARels=%aljamia% -x"%Data%" -p"%BaseFolder%" -o"%RepFolder%\Q2A_Rels.xls" -aQ2A_Rels -i"[1]" -j"[q]" -k"[especie]" -f"[q]!~P00761" -R1
REM set cardenio_q=%cardenio% -a%%i_q -p%RepFolder% -t"%baseFolder%\tags_%%i_q.txt"
REM set sanxot_q2Q=%sanxot% -p%RepFolder% -d"%%i_q_newData.txt" -r"%%i_q_newRels.txt" -a%%i_q2Q_varN_inOuts -g  
REM set sanxot_Q2c=%sanxot% -p%RepFolder% -d"%%i_q2Q_varN_inOuts_higherLevel.tsv" -r"%BaseFolder%\q2c_Rels.xls" -a%%i_Q2c -g 
REM set sanxot_Q2A=%sanxot% -p%RepFolder% -d"%%i_q2Q_varN_inOuts_higherLevel.tsv" -r"%RepFolder%\Q2A_Rels.xls" -a%%i_Q2A -g -f -V"%%i_Q2c_infoFile.txt" --tags=!ecoli

REM for %%i in (H L) do (
		REM if not exist %BaseFolder%\%RepFolder% md %BaseFolder%\%RepFolder%
	REM start /affinity 7FF "CALCULATION_%%i" cmd.exe /K "(%aljamiaQ2ARels% & %cardenio_q% & %sanxot_q2Q% & %sanxot_Q2c% & %sanxot_Q2A%)"
	REM )

REM REM H/L for averaged protein
REM set sanxotQ2C_inOuts=%sanxot% -p%RepFolder% -d"%%i-proteome_q.txt" -r"%BaseFolder%\q2c_Rels.xls" -a%%i_Q2c_varN_inOuts -gD 
REM REM set sanxotsieveQ2C=%sanxotsieve% -p%RepFolder% -d"%%i-proteome_q.txt" -r"%BaseFolder%\q2c_Rels.xls" -a%%i_Q2c_varN_NoOuts -f0.01 -V"%%i_Q2c_varN_inOuts_infoFile.txt" 
REM REM set sanxotQ2C_NoOuts=%sanxot% -p%RepFolder% -d"%%i-proteome_q.txt" -r"%%i_Q2c_varN_NoOuts_tagged.tsv" -a%%i_Q2c_varN_NoOuts -o"%%i_category.xls" -g -V"%%i_Q2c_varN_inOuts_infoFile.txt" -f --tags=!out
REM REM set sanxotC2A=%sanxot% -a%%i_C2A -p%RepFolder% -d"%%i_category.xls" -C -g
REM set sanxotQ2A=%sanxot% -a%%i_Q2A -p%RepFolder% -d"%%i-proteome_q.txt" -r"%RepFolder%\Q2A_Rels.xls" -gf -V"%%i_Q2c_varN_inOuts_infoFile.txt" --tags=human	

REM for %%i in (HvsL) do (
		REM if not exist %BaseFolder%\%RepFolder% md %BaseFolder%\%RepFolder%
	REM start /affinity 7FF "CALCULATION_%%i" cmd.exe /K "(%sanxotQ2C_inOuts% & %sanxotQ2A%)"
	REM )
