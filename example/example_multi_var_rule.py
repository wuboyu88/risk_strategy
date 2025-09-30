"""
多维度策略测算代码执行顺序：
1. 读入数据并进行数据预处理；
2. 批量化自动化生成决策树并进行决策树规则抽取和解析；
3. 自动筛选效果好的多维度规则；
4. 多维度策略分析结果统计和汇总；
5. 基于xlsxwriter包自动化输出多维度策略测算结果分析文档；
"""

import pandas as pd
import os
import datetime
import numpy as np
import xlsxwriter
from sklearn.impute import SimpleImputer
from core.multi_var_rule import MultiVarRule
from core.multi_var_excel_template import get_summary, std_result_output

# TODO 设置seed保证结果可以复现，但实际上偶尔还会出现结果不一致的情况，待修正
np.random.seed(1234)

# **********1. 读入数据并进行数据预处理**********
# 数据存储路径，在实操时要换成自己本地的路径
path = 'C:/Users/oceanum/Desktop/risk_strategy/example/'

# 分析结果输出路径
path_result = f'{path}multi_var_rule_result/'
if not os.path.exists(path_result):
    os.makedirs(path_result)

# 策略测算生成的Excel文件名
excel_name = f"授信审批场景多维度策略测算结果{datetime.datetime.now().strftime('%Y%m%d%H')}.xlsx"

# 读取变量数据字典
var_dict = pd.read_excel(f'{path}data/待分析变量的数据字典.xlsx')
var_dict['变量名'] = var_dict['变量名'].astype(str).str.lower()

# 3. 解释并配置策略测算过程中的各种参数
'''
# 1. 数据预处理参数
sample_range          分析样本的时间区间
na_threshold          在变量处理过程中，剔除单一值占比大于等于na_threshold的变量
sample_type           样本类别，进行建模的时候抽取的样本类别，如分产品、分地域建模等
sample_type_col       样本类别标签所在的列
sample_type_target    不同类别样本对应的目标字段
target_ripe           目标字段对应的样本是否成熟标签
target_del_col        在最终建模的时候，剔除不同目标字段对应的不需要进入分析的字段
# 2. 决策树建模、规则筛选参数
num_combination       每次取num_combination个变量进行随机组合构建决策树
fpd_random            如果建模的目标字段为fpd_N_act，假如变量有1000种组合方式，则从随机抽取1000*fpd_random 种组合进行建模,因为组合方式太大，很多情况下组合的规则接近，所以进行组合数限制
dpd_random            如果建模的目标字段为mob_dpd_N_act，假如变量有1000种组合方式，则从随机抽取1000*dpd_random 种组合进行建模
need_remove_na_row    是否剔除有空值的行进行建模
sample_multiple       对训练集样本进行抽样，sample_cnt为好样本是坏样本的多少倍
tree_depth            决策树最大深度,理论上决策树的最大深度为log2(建模样本量),深度取值越大决策树越复杂,建议取值2-4
prob_threshold        筛选Bad_rate>prob_threshold的多维度规则。若建模样本bad_rate为a，通常取prob_threshold>=3*a，即Lift>=3
# 3. 决策树规则输出参数
excel_name            输出的excel名称
start = 1             输出规则开始编号
ana_people            分析人，在输出决策树规则序号时候，从序号中能够识别出分析人是谁
'''

sample_range = '202108-202110'
na_threshold = 0.9

# 可同时分析不同样本类型的样本
sample_type = ['Total']

# 当分析的样本类型只有Total时，sample_type_col={}
sample_type_col = {}
# 分析的样本类型为非Total时，获取样本类型标签对应的字段及在字段中的取值
# sample_type_col = {
#                    '类型1': ['order_type', ['类型1']],
#                    '类型2': ['order_type', ['类型2']]
#                   }

# 分析全量样本在目标字段为fpd_30_act和mob3_dpd_30_act时的效果
sample_type_target = {'Total': ['fpd_30_act', 'mob3_dpd_30_act']}
target_ripe = {'fpd_30_act': ['agr_fpd_30'], 'mob3_dpd_30_act': ['agr_mob3_dpd_30']}
target_del_col = {'fpd_30_act': ['agr_fpd_30', 'mob3_dpd_30_act', 'agr_mob3_dpd_30'],
                  'mob3_dpd_30_act': ['agr_fpd_30', 'fpd_30_act', 'agr_mob3_dpd_30']}

# 每次随机抽取3个变量与目标字段一起构建决策树
num_combination = 3

# 引入的0-1均匀分布随机数取值与预设的值进行比较，控制生成的决策树数量，防止生成太多信息重复的决策树
fpd_random = 0.1
dpd_random = 0.1

# need_remove_na_row为True表示在决策树建模时剔除有缺失值的行，为False则基于SimpleImputer函数填充每列的缺失值，strategy等于'most_frequent'、'mean'、'median'、'constant'，分别表示基于众数、均值、中位数、进行缺失值填充
need_remove_na_row = True
if not need_remove_na_row:
    impute = SimpleImputer(missing_values=[np.nan], strategy='most_frequent')
else:
    impute = None

# 在建模时，若样本不均衡，可对好样本进行抽样建模，保证好坏比为sample_multiple:1
sample_multiple = 3

# 决策树深度
tree_depth = 2

# sample_multiple = 3时，表示建模样本bad_rate为0.25，prob_threshold=0.5表示最终筛选Lift>=2的样本进行泛化
prob_threshold = 0.5
ana_people = 'fzp'
start = 1

# 在进行数据预处理时，key_columns表示非变量字段
key_columns = []
for i in target_del_col.keys():
    key_columns.extend(target_del_col[i])

# 4.读入数据并进行数据预处理
my_data = pd.read_csv(f'{path}data/rule_data.csv')
my_data = my_data[
    (my_data['apply_mth'] >= '2021-08') & (my_data['apply_mth'] <= '2021-10') & (my_data['if_loan_in_30'] == 1)]
my_data.drop(labels=['apply_day', 'apply_week', 'apply_mth', 'apply_refuse_flag', 'apply_id', 'product_name',
                     'agr_fpd_15', 'fpd_15_act', 'if_loan_flag', 'if_loan_in_30'], axis=1, inplace=True)

# 处理缺失值：变量中取值为-999，-9999，-999999代表该取值缺失
for i in my_data.columns[my_data.dtypes != 'object']:
    my_data[i][my_data[i].map(lambda x: x in [-999, -9999, -999999])] = np.nan

# 处理分类型变量
for i in my_data.columns[my_data.dtypes == 'object']:
    my_data[i] = my_data[i].map(lambda x: str(x).strip())
    my_data[i][my_data[i].map(lambda x: x in ['-999', '-9999', '-999999'])] = np.nan
    try:
        my_data[i] = my_data[i].astype('float64')
    except:
        if i not in key_columns:
            print(f'删除非数值型变量： {i}')
            del my_data[i]

# 处理灰样本
my_data['mob3_dpd_30_act'] = my_data['mob3_dpd_30_act'].map(lambda x: 1 if x == 1 else 0)

# 剔除单一值占比超过na_threshold的变量
del_var_01 = []
for var in my_data.columns:
    most_value_rate = my_data[var].value_counts(dropna=False, normalize=True).tolist()[0]
    if var not in key_columns and most_value_rate >= na_threshold:
        print(f'{var} 众数占比：{most_value_rate} ，需删除')
        del_var_01.append(var)
my_data.drop(labels=del_var_01, axis=1, inplace=True)

# 缺失值填充(不是很合理，之后考虑去掉)
# TODO 没有用train_data = my_data.copy()?
train_data = my_data
for i in train_data.columns[train_data.dtypes != 'object']:
    train_data[i].fillna(train_data[i].mean(), inplace=True)

for i in train_data.columns[train_data.dtypes == 'object']:
    train_data[i].fillna(train_data[i].mode(), inplace=True)

# 剔除相关性高的变量
del_var_02 = []
for i in set(train_data.columns) - set(key_columns):
    if i in del_var_02:
        continue
    for j in set(train_data.columns) - set(key_columns):
        if i == j or j in del_var_02:
            continue
        roh = np.corrcoef(train_data[i], train_data[j])[0, 1]
        if abs(roh) >= 0.75:
            print(roh)
            if np.random.rand(1)[0] >= 0.5:
                del_var_02.append(i)
            else:
                del_var_02.append(j)

my_data.drop(labels=set(del_var_02), axis=1, inplace=True)

# 最终建模变量数
final_model_var_num = len(set(my_data.columns) - set(key_columns))
print(final_model_var_num)

# **********2. 批量化自动化生成决策树并进行决策树规则抽取和解析(tree_rule_df)**********
# **********3. 批自动筛选效果好的多维度规则(tree_rule_df_04)**********
# **********4. 多维度策略分析结果统计和汇总(tree_summary)**********
multi_var_rule = MultiVarRule(data=my_data, var_dict=var_dict, final_model_var_num=final_model_var_num,
                              sample_range=sample_range, sample_type_target=sample_type_target, target_ripe=target_ripe,
                              target_del_col=target_del_col, sample_type=sample_type, sample_type_col=sample_type_col,
                              num_combination=num_combination, fpd_random=fpd_random, dpd_random=dpd_random,
                              need_remove_na_row=need_remove_na_row, sample_multiple=sample_multiple,
                              tree_depth=tree_depth, impute=impute, prob_threshold=prob_threshold, start=start,
                              ana_people=ana_people)

# 决策树规则结果
tree_rule_df, tree_rule_df_04, tree_summary = multi_var_rule.get_tree_rule_result()

# **********5. 基于xlsxwriter包自动化输出多维度策略测算结果分析文档**********
wb = xlsxwriter.Workbook(f'{path_result}{excel_name}')
get_summary(wb=wb, data=tree_summary, sheet_name='0.多维度策略筛选说明', start=0)
std_result_output(wb=wb, sheet_name='1.多维度策略测算结果汇总', data=tree_rule_df, offset=0)
std_result_output(wb=wb, sheet_name='2.多维度策略解析和筛选', data=tree_rule_df_04, offset=0)
wb.close()
