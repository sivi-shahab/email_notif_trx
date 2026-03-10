/*
 * UREQ-9594 Email Notifikasi dan Otomasi Cancel Transaksi Valas yg Gagal ke TIBS (DWH)
 * Last Updated : 03-05-2026
 * 
 */

-- =================================
--  Datamart
-- =================================

with DATA_FAILED as (
	SELECT
		*
--	into #DATA_FAILED
	from CURRENT_IB_LOG_CRP_USR_FIN_ACTV fin
	where 1=1 
		and (lower(fin.prodsrvc_cd) not like '%fsc%' or fin.prodsrvc_cd is null)
		and fin.mnu_cd not in ('MNU_PCC_FO2_005003','MNU_PCC_FO2_005004','MNU_PCC_FO2_005035',
	                           'MNU_PCC_FO2_008038','MNU_PCC_FO2_008033','MNU_PCC_FO2_008811',
	                           'MNU_PCC_FO2_008812','MNU_PCC_FO2_008813','MNU_PCC_FO2_008814',
	                           'MNU_PCC_FO2_007006','MNU_PCC_FO2_007005','MNU_PCC_FO2_007010',
	                           'MNU_PCC_FO2_007009','MNU_PCC_FO2_008005','MNU_PCC_FO2_008004','MNU_PCC_FO2_008003')
	    and (fin.sts ='EXECUTED_FAILED' or is_err ='Y')
	    and cast(fin.instruct_dt as date) between cast(DATEADD(MONTH, DATEDIFF(MONTH, 0, GETDATE()) - 1, 0) as date) and EOMONTH(DATEADD(MONTH, -1, GETDATE()))
)
SELECT
	  fin.instruct_dt
	, exe.executed_dt as tanggal_trx
	, concat (fin.actn_for_cust_id, ' - ', fin.actn_for_cust_nm) as nama_perusahaan
	, fin.sys_ref_no as id_transaksi
    , fin.sys_doc_no as no_dokumen
    , baseftdtl.treasury_ref_no as ticket_emx
    , langprd.value as tipe_transaksi
    , fin.debit_acct_no as debit_account_no
    , fin.debit_acct_nm as debit_account_name
    , fin.debit_acct_curr as debit_account_curr
    , fin.credit_acct_no as credit_account_no
    , fin.credit_acct_nm as credit_account_name
    , exe.crdt_acct_ccy_cd as credit_account_curr
    , fin.credit_bank_nm as nama_bank_tujuan
    , fin.trx_ccy_cd as amount_curr
    , fin.trx_amount as amount_trx
    , COALESCE(ftcharges.ch_ccy_cd,fin.trx_ccy_cd) as fee_curr
    , case
           when ftcharges.total_charge is not null then ftcharges.total_charge
           else fin.total_amount - fin.trx_amount
       end as fee_trx
    , exe.debit_eq_amt as total_debit
    , fin.debit_acct_curr as total_debit_curr
    , null as no_reff
    , billdetail.remark as berita
    , fin.instruct_mode as mode_instruksi
    , fin.instruct_dt as tanggal_instruksi
	, billmaster.ext_details as berita_tambahan 
	, exe.err_map_cd as error_code
	, exe.err_map_nm as error_desc
--	, fin.is_err,fin.err_map_cd,fin.err_map_nm,fin.sts
--    , exe.is_err, exe.err_map_cd, exe.err_map_nm
--from DATA_FAILED fin
from #DATA_FAILED fin
left join CURRENT_IB_LOG_CRP_EXECUTION exe
	on exe.sys_ref_no = fin.sys_ref_no
left join HISTORY_IB_PC_BASE_FT_MSTR baseftmaster
	on baseftmaster.pcash_ref_no = fin.sys_ref_no
left join HISTORY_IB_PC_BASE_FT_DTL baseftdtl
	on baseftdtl.base_ft_mstr_id = baseftmaster.id
left join CURRENT_IB_PCC_LANG_RESOURCES langprd
	on concat('code.', fin.prodsrvc_cd) = langprd.reference and langprd.lang = 'en'
left join (
        select base_ft_dtl_id, ch_ccy_cd ,sum(total_ch_amt) as total_charge
        from CURRENT_IB_PC_FT_CHARGES
        where total_ch_amt <> 0
        group by base_ft_dtl_id, ch_ccy_cd
    ) ftcharges on ftcharges.base_ft_dtl_id = baseftdtl.id
left join HISTORY_IB_PC_PAY_BILL_MSTR billmaster
	on billmaster.pcash_ref_no = fin.sys_ref_no
left join HISTORY_IB_PC_PAY_BILL_DTL billdetail
	on cast(billdetail.bill_pay_id as varchar) = CAST(billmaster.id as varchar)
	
	
	
	
	
	
-- =================================
--  Datamart M-SMILE
-- =================================
with DATA_FAILED AS (
	SELECT
	    *
--	into #DATA_MSMILE_FAILED
	from stg_host.dbo.HISTORY_MSP_data_trx_valas
	WHERE 1=1
	AND resp_code <> '00'
--	and (errordesc is not null or errordesc <> '')
)
select
	  created_date as tanggal_trx
	, D.CFNA1 as nama_nasabah
	, null as id_transaksi
	, null as no_dokumen
	, ticketid as ticket_emx
	, case 
	  	when institution_code = 'OVB Valas' then 'Valas Overbooking'
	  	else 'International'
	  end as tipe_transaksi
	, CAST([dbo].[fn_unmasking_msp](account_source) AS VARCHAR) as debit_account_no
	, B.Card_Holder as debit_account_name
	, custsellccy as debit_account_curr
	, CAST([dbo].[fn_unmasking_msp](destination_code) AS VARCHAR) as credit_account_no
	, destination_name as credit_acccount_name
	, custbuyccy as credit_account_curr 
	--nama_bank_tujuan
	, amountccy as amount_curr
	, amount as amount_trx
	, fee as fee_trx
	, amountccy as fee_curr
	--total_debit
	--total_debit_curr
	, no_ref as no_reff
	--berita
	--mode_instruksi
	--tanggal_instruksi
	--berita_tambahan
	, resp_code as error_code
	, errordesc as error_desc
--FROM DATA_FAILED
from #DATA_MSMILE_FAILED A
left join CURRENT_MSP_Account_List B
	on A.gcn_number = B.gcn_number
left join CURRENT_DDMast C 
	on CAST([dbo].[fn_unmasking_msp](account_source) AS VARCHAR) = C.ACCTNO
left join CURRENT_CFMAST D
	on C.CIFNO = D.CFCIF#  
--left join CURRENT_DDMast D
--	on CAST([dbo].[fn_unmasking_msp](destination_code) AS VARCHAR) = D.ACCTNO
--where custsellccy <> C.DDCTYP
--where custbuyccy <> D.DDCTYP
--	where fee <> 0








-- =================================
--  DRAFT
-- =================================


SELECT is_err,err_map_cd,err_map_nm, sts
from #DATA_FAILED;
SELECT * from CURRENT_IB_LOG_CRP_EXECUTION;



SELECT *
from #DATA_FAILED;


SELECT * from #DATA_MSMILE_FAILED


SELECT *  from CURRENT_MSP_Account_List;


SELECT 
	*
from stg_host_restore.dbo.mapping_silverlake
where TABLE_NAME = '%MSP%'

    