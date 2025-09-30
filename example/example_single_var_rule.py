"""
单维度策略测算代码执行顺序：
1. 读入数据并进行数据预处理；
2. 变量描述性统计分析；
3. 策略测算效果分析和筛选；
4. 获取变量分箱结果明细；
5. 变量分析和筛选情况；
6. 基于xlsxwriter包自动化输出策略测算结果；
7. 待泛化规则
8. 待泛化规则自动化输出
"""

from core.single_var_rule import SingleVarRule
from core.single_var_excel_template import (var_summary_result_output, summary_result_output, details_result_output,
                                            var_summary_result_output_01)
import os
import datetime
import pandas as pd
import numpy as np
import xlsxwriter

# **********1. 读入数据并进行数据预处理**********
# 数据存储路径，在实操时要换成自己本地的路径
path = 'C:/Users/oceanum/Desktop/risk_strategy/example/'

# 分析结果输出路径
path_result = f'{path}single_var_rule_result/'
if not os.path.exists(path_result):
    os.makedirs(path_result)

#  加载策略测算生成的Excel文件名
excel_name = f"Var_ana_result_{datetime.datetime.now().strftime('%Y%m%d%H')}.xlsx"

# 5.读入数据并进行数据预处理

# 读取变量数据字典
var_dict = pd.read_excel(path + 'data/待分析变量的数据字典.xlsx')
var_dict['变量名'] = var_dict['变量名'].map(lambda x: str(x).lower().replace('\t', ''))

# 加载数据
my_data = pd.read_csv(f'{path}data/rule_data.csv')
my_data = my_data[
    (my_data['apply_mth'] >= '2021-08') & (my_data['apply_mth'] <= '2021-10') & (my_data['if_loan_in_30'] == 1)]

# 删除不需要分析的字段
my_data.drop(labels=['apply_day', 'apply_week', 'apply_mth', 'apply_refuse_flag',
                     'apply_id', 'product_name', 'agr_fpd_15', 'fpd_15_act', 'if_loan_flag',
                     'if_loan_in_30'], axis=1, inplace=True)

# 处理缺失值：变量中取值为-999，-9999，-999999代表该取值缺失
for i in my_data.columns[my_data.dtypes != 'object']:
    my_data[i][my_data[i].map(lambda x: x in (-999, -9999, -999999))] = np.nan

# 处理分类型变量
for i in my_data.columns[my_data.dtypes == 'object']:
    my_data[i] = my_data[i].map(lambda x: str(x).strip())
    my_data[i][my_data[i].map(lambda x: x in ['-999', '-9999', '-999999'])] = np.nan
    try:
        my_data[i] = my_data[i].astype('float64')
    except:
        del my_data[i]

# 处理灰样本
my_data['mob3_dpd_30_act'] = my_data['mob3_dpd_30_act'].map(lambda x: 1 if x == 1 else 0)

'''
配置函数所需的各种参数
seq                 变量计数开始序号，若有10个变量，计算结果为seq,seq+1,...,seq+9；
sample_type         测算样本类型，本节中的代码支持同时测算多个不同类型的样本，如可同时对不同产品样本进行策略挖掘；
sample_type_col     若测算样本是全量样本（Total），则不需要配置该参数，否则需配置该参数，指名样本类型从哪个字段获取如何获取；
sample_type_target  测算不同样本类型时对应要分析的目标字段；
target_ripe         获取目标字段对应的是否成熟标签；
target_del_col      筛选完样本后，最终应只剩下待测算变量和目标字段，目标字段在最后一列。该参数表示删除不需要用到的字段；
sub_div_bin         头部和尾部需要精细化分析的样本占比（比如5%，表示首尾5%的样本需要精细化分箱分析）；
target_min_rate     不同目标字段对应的分箱中，每箱最小占比；
min_num             每箱最小样本数；
hit_num             虽然设置了min_num参数，但是因为数据分布不均匀，筛选出来的分箱样本量可能会小于min_num。虽然最终的分箱满足其他预设的各种条件，如Lift表现较好，但是若样本量太少不满足大数定律也是不建议作为规则使用的，hit_num参数就是在min_num参数的基础上，对筛选规则触碰样本进行强制限制，小于该值不筛选该规则
sample_type_lift    规则阈值确定后，筛选的样本要满足的最小lift，不同目标字段，可设置不同的lift，基于lift衡量规则效果；
ana_people          分析人
'''

# 参数值设置
seq = 1
sample_range = '202108-202110'
sample_type = ['Total']
sample_type_col = None
sample_type_target = {'Total': ['fpd_30_act', 'mob3_dpd_30_act']}
target_ripe = {'fpd_30_act': ['agr_fpd_30'], 'mob3_dpd_30_act': ['agr_mob3_dpd_30']}
target_del_col = {'fpd_30_act': ['agr_fpd_30', 'agr_mob3_dpd_30', 'mob3_dpd_30_act'],
                  'mob3_dpd_30_act': ['agr_mob3_dpd_30', 'agr_fpd_30', 'fpd_30_act']}
sub_div_bin = 0.1
target_min_rate = {'fpd_30_act': [0.015], 'mob3_dpd_30_act': [0.02]}
min_num = 40
hit_num = 30
sample_type_lift = {'Total': {'fpd_30_act': 1.8, 'mob3_dpd_30_act': 3}}
ana_people = 'fzp'

# 若sample_type需测算类型1和类型2的样本，类型1和类型2所在的字段为ordertype，sample_type_col参数示例如下
# sample_type_col = {
#                    '类型1': ['ordertype', ['类型1']],
#                    '类型2': ['ordertype', ['类型2']]
#                   }

single_var_rule = SingleVarRule(my_data=my_data, var_dict=var_dict, sample_range=sample_range,
                                sample_type_target=sample_type_target, target_ripe=target_ripe,
                                target_del_col=target_del_col, target_min_rate=target_min_rate,
                                sample_type_lift=sample_type_lift, ana_people=ana_people,
                                sample_type_col=sample_type_col)

# **********2. 变量描述性统计分析**********
var_select_01 = single_var_rule.describe_stat_ana()

# **********3. 策略测算效果分析和筛选**********
filter2 = single_var_rule.bin_result_summary_final(var_select_01)

# **********4. 获取变量分箱结果明细**********
bins_result_detail = single_var_rule.bin_result_detail(filter2)

# **********5. 变量分析和筛选情况**********
summary_info = single_var_rule.get_summary(filter2)

# **********6. 基于xlsxwriter包自动化输出策略测算结果**********
wb = xlsxwriter.Workbook(path_result + excel_name)
var_summary_result_output(wb=wb, sheetname='变量筛选汇总', data=summary_info, start=0)
summary_result_output(wb=wb, sheetname='1.变量基础分析和筛选', data=var_select_01)
details_result_output(wb=wb, sheetname='2.变量分箱', data=bins_result_detail, suoyin=0, ana_people=ana_people)
summary_result_output(wb=wb, sheetname='3.变量效果分析和筛选', data=filter2)  # 此处因分析的变量较少，未对筛选出来的规则使用的变量进行相关性分析和筛选
wb.close()

# **********7. 待泛化规则**********
df_rule_dict = single_var_rule.get_rule_dict(filter2)

# **********8. 待泛化规则自动化输出**********
wb = xlsxwriter.Workbook(path_result + '规则字典.xlsx')
var_summary_result_output_01(wb=wb, sheetname='规则字典', data=df_rule_dict)
wb.close()
