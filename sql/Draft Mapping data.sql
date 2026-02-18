/*
 * UREQ-9594 Email Notifikasi dan Otomasi Cancel Transaksi Valas yg Gagal ke TIBS (DWH)
 * Last Updated : 10-27-2025
 * 
 */


/*
 * MEGABIZ
 */
with single as (
    SELECT distinct
       concat (fin.actn_for_cust_id, ' - ', fin.actn_for_cust_nm) as "Corporate"
       , fin.actn_for_cust_nm     AS "Customer Name"
       , fin.actn_for_cust_id     as corp_id
       , fin.sys_ref_no           as "Transaction ID"
       , fin.sys_doc_no           as "Document No"
       , langmn.value             as "Menu"
       , langprd.value            as "Product"
       , fin.beneficiary_ref_no   as "Customer Reference Number"
       , fin.debit_acct_no        as "Debit Account Number"
       , fin.debit_acct_nm        AS "Debit Acccount Name"
       , fin.credit_acct_no       as "Credit Account Number"
       , fin.credit_acct_nm       as "Credit Account Name"
       , fin.credit_bank_nm       as "Beneficiary Bank"
       , fin.instruct_dt          as "Instruction Date"
       , fin.instruct_mode        AS "Instruct Mode"
       , fin.log_dt               as "Last Action Date"
       , fin.credit_bank_nm       AS "Bank Tujuan"
       , case
          when returntrx.id is not null
          then 'Yes'
          else 'No'
       end as "Retur Status"
       , fin.file_nm              as "File Name"
       , biller.cd                as "Biller Code"
       , biller.nm                as "Biller Name"
    ----   concat_ws (' <==> ', billinst1.value, billinst2.value) as "Billing ID",
       , concat(billinst1.value, billinst2.value)   as "Billing ID"
       , cast(billinst1.value as varchar)           as "Billing ID 1", cast(billinst2.value as varchar) as "Billing ID 2"
       , cast(taxaddt.value as varchar)             as "Tax Payer Name"
       , cast(taxaddt2.value as varchar)            as test
       , cast(billdetail.inst_cd as varchar)        as inst_cd
       , cast(billdetail.remark as varchar)         as remark
       , fin.debit_acct_curr      as "Debit Account Currency"
       , exe.crdt_acct_ccy_cd     as "Credit Account Currency"
       , fin.trx_ccy_cd           as "Transaction Amount Currency"
       , exe.debit_eq_amt         as "Debit Equivalent Amount"
       , exe.crdt_eq_amt          as "Credit Equivalent Amount"
       , exe.executed_dt          AS "Excecuted Date"
       , baseftdtl.treasury_ref_no AS "Ticket No.EMX"
    /*   , case
         when fin.debit_acct_curr   = 'IDR' then exe.debit_eq_amt
         when exe.crdt_acct_ccy_cd  = 'IDR' then exe.crdt_eq_amt
         when fin.debit_acct_curr <> 'IDR' and exe.crdt_acct_ccy_cd <> 'IDR' and fin.trx_ccy_cd <> 'IDR' then j.JFXRT8*fin.trx_amount
         else fin.trx_amount
       end as nominal_idr
       , isnull(case
          when fin.actn_for_cust_id = 'TEST' then 0
          when total_charge is not null then ftcharges.total_charge
       end,0) as charges_idr*/
       , j.JFXRT8        as trx_rate
       , j2.JFXRT8       as debit_rate
       , j3.JFXRT8       as credit_rate
       , fin.trx_amount  as "Transaction Amount"
--       , fin.remark      AS "Berita"
       , case
           when ftcharges.total_charge is not null then ftcharges.total_charge
           else fin.total_amount - fin.trx_amount
       end as "Charges"
       , fin.total_amount as "Total Amount"
       , ftcharges.total_charge
       , case
         when fin.debit_acct_curr  = 'IDR' then exe.debit_eq_amt
         when exe.crdt_acct_ccy_cd  = 'IDR' then exe.crdt_eq_amt
         when fin.debit_acct_curr <> 'IDR' and exe.crdt_acct_ccy_cd <> 'IDR' and fin.trx_ccy_cd <> 'IDR' then j.JFXRT8*fin.trx_amount
         else fin.trx_amount
       end as nominal_idr
       , case
          when isnull(total_charge,0) = 0 and isnull(case when ftcharges.total_charge is not null then ftcharges.total_charge
                                                          else fin.total_amount - fin.trx_amount
                                                          end,0) = 0  then 0
          when fin.debit_acct_curr <> 'IDR' and exe.crdt_acct_ccy_cd <> 'IDR' and fin.trx_ccy_cd <> 'IDR' and total_charge = 0 then 0
          when fin.debit_acct_curr <> 'IDR' and exe.crdt_acct_ccy_cd <> 'IDR' and fin.trx_ccy_cd <> 'IDR' and ftcharges.total_charge = 50000 then ftcharges.total_charge
          when fin.debit_acct_curr <> 'IDR' and exe.crdt_acct_ccy_cd <> 'IDR' and fin.trx_ccy_cd <> 'IDR'
             then j.JFXRT8*(ftcharges.total_charge)
         else (case when ftcharges.total_charge is not null then ftcharges.total_charge
                    else fin.total_amount - fin.trx_amount end)
       end as charges_idr
        , baseftmaster.ext_details AS "Berita Tambahan"
        , fin.sts
        , exe.is_err
    from CURRENT_IB_LOG_CRP_USR_FIN_ACTV fin
    left join CURRENT_IB_PCC_LANG_RESOURCES langmn on concat('menu.', fin.mnu_cd) = langmn.reference and langmn.lang = 'en'
    left join CURRENT_IB_PCC_LANG_RESOURCES langprd on concat('code.', fin.prodsrvc_cd) = langprd.reference and langprd.lang = 'en'
    left join CURRENT_IB_PCC_LANG_RESOURCES langsts on fin.sts = langsts.reference and langsts.lang = 'en'
    left join HISTORY_IB_PC_PAY_BILL_MSTR billmaster on billmaster.pcash_ref_no = fin.sys_ref_no
    left join HISTORY_IB_PC_PAY_BILL_DTL billdetail on cast(billdetail.bill_pay_id as varchar) = CAST(billmaster.id as varchar)
    left join CURRENT_IB_PAY_INST biller on cast(biller.cd as varchar) = cast(billdetail.inst_cd as varchar)
    left join CURRENT_IB_PC_PAY_BILL_INST billinst1 on (cast(billinst1.bill_pay_dtl_id as varchar) = cast(billdetail.id as varchar) and billinst1.idx = 0)
    left join CURRENT_IB_PC_PAY_BILL_INST billinst2 on (cast(billinst2.bill_pay_dtl_id as varchar) = cast(billdetail.id as varchar) and billinst2.idx = 1)
    left join HISTORY_IB_PAY_TAX_DTL taxdtl on taxdtl.posting_ref_no = fin.sys_ref_no
    left join CURRENT_IB_PC_TAX_ADDITIONAL_DATA taxaddt on (cast(taxaddt.tax_detail_id as varchar) = cast(taxdtl.id as varchar)) and cast(taxaddt."key" as varchar) = 'namaWp'
    left join CURRENT_IB_PC_TAX_ADDITIONAL_DATA taxaddt2 on (cast(taxaddt2.tax_detail_id as varchar) = cast(taxdtl.id as varchar)) and cast(taxaddt2."key" as varchar) = 'idWp'
    left join CURRENT_IB_LOG_CRP_EXECUTION exe on exe.sys_ref_no = fin.sys_ref_no
    left join HISTORY_IB_PC_BASE_FT_MSTR baseftmaster on baseftmaster.pcash_ref_no = fin.sys_ref_no
    left join HISTORY_IB_PC_BASE_FT_DTL baseftdtl on baseftdtl.base_ft_mstr_id = baseftmaster.id
    left join (
        select base_ft_dtl_id, sum(total_ch_amt) as total_charge
        from CURRENT_IB_PC_FT_CHARGES
        group by base_ft_dtl_id
    ) ftcharges on ftcharges.base_ft_dtl_id = baseftdtl.id
    left join current_ib_return_trx_history returntrx on returntrx.host_ref_no = exe.host_ref_no
    left join [10.11.88.218].stg_host.dbo.HISTORY_JHFXRT j on
       fin.trx_ccy_cd  = j.JFXCOD
       and dbo.fn_date_to_julian(cast(fin.instruct_dt as date)) = j.julian_mis_Date
    left join [10.11.88.218].stg_host.dbo.HISTORY_JHFXRT j2 on
       fin.debit_acct_curr  = j2.JFXCOD
       and dbo.fn_date_to_julian(cast(fin.instruct_dt as date)) = j2.julian_mis_Date
    left join [10.11.88.218].stg_host.dbo.HISTORY_JHFXRT j3 on
       exe.crdt_acct_ccy_cd  = j3.JFXCOD
       and dbo.fn_date_to_julian(cast(fin.instruct_dt as date)) = j3.julian_mis_Date
    where (lower(fin.prodsrvc_cd) not like '%fsc%' or fin.prodsrvc_cd is null)
    and fin.mnu_cd not in ('MNU_PCC_FO2_005003','MNU_PCC_FO2_005004','MNU_PCC_FO2_005035',
                           'MNU_PCC_FO2_008038','MNU_PCC_FO2_008033','MNU_PCC_FO2_008811',
                           'MNU_PCC_FO2_008812','MNU_PCC_FO2_008813','MNU_PCC_FO2_008814',
                           'MNU_PCC_FO2_007006','MNU_PCC_FO2_007005','MNU_PCC_FO2_007010',
                           'MNU_PCC_FO2_007009','MNU_PCC_FO2_008005','MNU_PCC_FO2_008004','MNU_PCC_FO2_008003')
    and fin.sts ='EXECUTED_FAILED'
    --and cast(fin.instruct_dt as date) between cast(DATEADD(MONTH, DATEDIFF(MONTH, 0, GETDATE()) - 1, 0) as date) and EOMONTH(DATEADD(MONTH, -1, GETDATE()))
)
--SELECT 
--    *
--FROM single;
SELECT
    "Excecuted Date" tanggal_transaksi                                
    "Customer Name" nama_nasabah,
    "Transaction ID" transaction_id,       
    "Document No" no_dokumen,     
    "Ticket No.EMX" ticket_emx,
    Product tipe_transaksi,
    "Debit Account Number",
    "Debit Account Currency",
    "Debit Acccount Name",
    concat("Debit Account Number"+' - '+"Debit Account Currency"+' - '+"Debit Acccount Name") from_rekening
    "Credit Account Number",
    "Credit Account Currency",
    "Credit Acccount Name",
    concat("Credit Account Number"+' - '+"Credit Account Currency"+' - '+"Credit Acccount Name") to_rekening
    "Bank Tujuan"
    "Transaction Amount Currency",
    "Transaction Amount",
    concat("Transaction Amount Currency"+' '+"Transaction Amount") jumlah,
    concat("Transaction Amount Currency"+' '+ Charges) AS biaya,
    "Debit Account Currency",
    "Debit Equivalent Amount",
    concat("Debit Account Currency"+" "+"Debit Equivalent Amount") total_debit,
--    No Referensi        : 12345678987654321
    remark berita
    "Instruct Mode" mode_intruksi,
    "Instruction Date" tanggal_intruksi
    "Berita Tambahan" berita_tambahan
FROM single
WHERE Product IN ('International Transfer');

select *
from CURRENT_IB_LOG_CRP_EXECUTION
WHERE is_err = 'Y'




/*
 * M-SMILE
 */
SELECT
    created_date AS tanggal_jam,
    
from [10.11.88.218].stg_host.dbo.history_MSP_data_trx_valas
WHERE 1=1
AND trx_code='Transfer Valas'
AND errorcode = 'N'


/*
 * Note
 */
SELECT
    *
FROM [10.11.88.218].stg_host.INFORMATION_SCHEMA.TABLES
where TABLE_NAME like '%MSP_data_trx%';
  
SELECT TOP 100 *
from [10.11.88.218].stg_host.dbo.history_MSP_data_trx_valas
WHERE 1=1
AND trx_code='Transfer Valas'
AND errorcode = 'N'
--and ticketid IS NOT NULL

SELECT DISTINCT value FROM CURRENT_IB_PCC_LANG_RESOURCES langprd
WHERE value LIKE '%%'


SELECT DISTINCT fin.sts, fin.is_err ,exe.is_err
FROM CURRENT_IB_LOG_CRP_USR_FIN_ACTV fin
left join CURRENT_IB_LOG_CRP_EXECUTION exe
on exe.sys_ref_no = fin.sys_ref_no
WHERE fin.sts IN ('FAILED', 'EXECUTION_FAIL', 'EXECUTED_FAILED','ERROR','REJECTED')
and (lower(fin.prodsrvc_cd) not like '%fsc%' or fin.prodsrvc_cd is null)
and fin.mnu_cd not in ('MNU_PCC_FO2_005003','MNU_PCC_FO2_005004','MNU_PCC_FO2_005035',
                           'MNU_PCC_FO2_008038','MNU_PCC_FO2_008033','MNU_PCC_FO2_008811',
                           'MNU_PCC_FO2_008812','MNU_PCC_FO2_008813','MNU_PCC_FO2_008814',
                           'MNU_PCC_FO2_007006','MNU_PCC_FO2_007005','MNU_PCC_FO2_007010',
                           'MNU_PCC_FO2_007009','MNU_PCC_FO2_008005','MNU_PCC_FO2_008004','MNU_PCC_FO2_008003')
--AND fin.is_last_activity =1


SELECT sts, is_err FROM CURRENT_IB_LOG_CRP_USR_FIN_ACTV 

SELECT actn_for_cust_nm, debit_acct_nm, debit_acct_nm FROM CURRENT_IB_LOG_CRP_USR_FIN_ACTV;
SELECT * FROM CURRENT_IB_PCC_LANG_RESOURCES;
SELECT * FROM HISTORY_IB_PC_PAY_BILL_MSTR;
SELECT * FROM HISTORY_IB_PC_PAY_BILL_DTL;
SELECT * FROM CURRENT_IB_PAY_INST biller;
SELECT * FROM CURRENT_IB_PC_PAY_BILL_INST;
SELECT * FROM HISTORY_IB_PAY_TAX_DTL;
SELECT * FROM CURRENT_IB_PC_TAX_ADDITIONAL_DATA;
SELECT * FROM CURRENT_IB_LOG_CRP_EXECUTION;
SELECT * FROM HISTORY_IB_PC_BASE_FT_MSTR;
SELECT treasury_ref_no, * FROM HISTORY_IB_PC_BASE_FT_DTL WHERE treasury_ref_no IS NOT NULL And treasury_ref_no <>'' ;
SELECT * FROM CURRENT_IB_PC_FT_CHARGES;
SELECT * FROM current_ib_return_trx_history;

SELECT fin.*
FROM CURRENT_IB_LOG_CRP_USR_FIN_ACTV fin
left join CURRENT_IB_PCC_LANG_RESOURCES langprd
    on concat('code.', fin.prodsrvc_cd) = langprd.reference and langprd.lang = 'en'
--WHERE langprd.value IN ('International Transfer')
WHERE langprd.value like ('%virtual%')


pc_base_ft_dtl field treasury_ref_no