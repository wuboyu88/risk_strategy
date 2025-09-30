"""
多维度策略泛化代码执行顺序：
1. 读入数据并进行数据预处理
2. 基于加载的函数进行策略自动泛化
3. 基于步骤2策略泛化结果筛选泛化效果好的规则集进行合并泛化
"""

import os
import pandas as pd
import numpy as np
from core.rule_generation import MultiVarRuleGeneration

# **********1. 读入数据并进行数据预处理**********
# 数据存储路径，在实操时要换成自己本地的路径
path = 'C:/Users/oceanum/Desktop/risk_strategy/example/'

# 测算结果路径
path_result = f'{path}multi_var_rule_result/'

# 泛化结果输出路径
path_rule = f'{path_result}generation_result/'
if not os.path.exists(path_rule):
    os.makedirs(path_rule)

# 读入测算环节筛选的待泛化规则
rules_dict = pd.read_excel(f'{path_result}授信审批场景多维度策略测算结果2022101409.xlsx',
                           sheet_name='2.多维度策略解析和筛选')

# 若generation_all为True表示泛化全量的规则，若为False表示只泛化人为筛选的规则。
generation_all = True
if generation_all:
    rules_dict = rules_dict
else:
    rules_dict = rules_dict[rules_dict['If_Choose'].str.contains('Y')]

# 3.读入数据并进行数据预处理
mydata = pd.read_csv(f'{path}data/rule_data.csv')

# 处理缺失值：变量中取值为-999，-9999，-999999代表该取值缺失
for i in mydata.columns[mydata.dtypes != 'object']:
    mydata[i][mydata[i].map(lambda x: x in [-999, -9999, -999999])] = np.nan

for i in mydata.columns[mydata.dtypes == 'object']:
    mydata[i] = mydata[i].map(lambda x: str(x).strip())
    mydata[i][mydata[i].map(lambda x: x in ['-999', '-9999', '-999999'])] = np.nan
    try:
        mydata[i] = mydata[i].astype('float64')
    except:
        pass

# 处理灰样本
mydata['mob3_dpd_30_act'] = mydata['mob3_dpd_30_act'].map(lambda x: 1 if x == 1 else 0)

# **********2. 基于加载的函数进行策略自动泛化**********
# 将多维度规则转换成单维度规则，之后用单维度策略泛化方法进行泛化
for rule_name in rules_dict['Rule_Name'].unique():
    print(f'{rule_name}正在生成多变量：')
    sub_multi_rule = rules_dict[rules_dict['Rule_Name'] == rule_name]
    sub_var_num = len(sub_multi_rule)
    i = 1
    sub_var = ''
    for row in sub_multi_rule.iterrows():
        if i < sub_var_num:
            sub_var = f"{sub_var}(x['{row[1]['Var']}']{row[1]['Direction']}{row[1]['Threshold']}) and "
        if i == sub_var_num:
            sub_var = f"{sub_var}(x['{row[1]['Var']}']{row[1]['Direction']}{row[1]['Threshold']})"
        i += 1
    mydata[rule_name] = mydata.apply(lambda x: 1 if eval(sub_var) else 0, axis=1)

''' # 泛化参数说明
target_ripe      获取目标字段对应的是否成熟标签，与测算环节参数一样
sample_type_col  若测算样本是整个样本的子集，需配置sample_type_col参数，指明样本类型从哪个字段获取，与测算环节参数一样
rules_dict       测算环节筛选的待泛化规则集
rule_all         当前已经在线上运行的所有规则对应的决策结果标签字段，1代表拒绝，0代表未拒绝
use_credit_flag  授信申请通过后是否用信标签字段，1代表用信，0代表未用信
circle_mth       申请月对应的字段，在进行策略泛化的时候的会按月进行泛化，分析策略触碰情况和风险表现情况
circle_week      申请周对应的字段，在进行策略泛化的时候会按申请周进行泛化，分析近10周策略触碰情况
circle_day       申请日对应的字段，在进行策略泛化的时候会按申请日进行泛化，分析近10日策略触碰情况
base_lift        策略泛化时，取额外触碰样本的Lift值与base_lift进行比较，若额外触碰Lift值大于base_lift则说明策略效果较好
subset_total     是否获取全量样本作为计算整体，若取值为False，则分母为全样本，计算各种指标时是从全量样本维度考虑的，若取值为True，则分母为样本类型对应的样本
'''

target_ripe = {'fpd_30_act': ['agr_fpd_30'], 'mob3_dpd_30_act': ['agr_mob3_dpd_30']}
# 分析的样本类型为非Total时，需基于sample_type_col获取样本类型标签对应的字段及在字段中的取值，具体示例如下所示
# sample_type_col = {
#                    '类型1': ['order_type', ['类型1']],
#                    '类型2': ['order_type', ['类型2']]
#                   }

# 对测算环节筛选的规则进行自动化泛化
multi_var_rule_generation = MultiVarRuleGeneration(data=mydata, rules_dict=rules_dict, rule_all='apply_refuse_flag',
                                                   use_credit_flag='if_loan_flag', circle_month='apply_mth',
                                                   circle_week='apply_week', circle_day='apply_day',
                                                   subset_total=True, sample_type_col=None, path_rule=path_rule,
                                                   target_ripe=target_ripe, base_lift=3, direction='>', cut_point=0)

multi_var_rule_generation.rule_combine_results()

# **********3. 基于步骤2策略泛化结果筛选泛化效果好的规则集进行合并泛化**********
# 接下来只为跑通代码流程，代码执行结果供参考。基于泛化效果好的规则集，重构一条规则进行泛化
mydata['all_need_online_rules'] = mydata.apply(
    lambda x: 1 if (x['Multi_Rule_fzp312'] > 0 or x['Multi_Rule_fzp359'] > 0 or x['Multi_Rule_fzp366'] > 0) else 0,
    axis=1)

multi_var_rule_generation.rule_combine_results_01(data=mydata, var='all_need_online_rules', cut_point=0, direction='>',
                                                  rule_name='all_need_online_rules',
                                                  rule_name_chinese='所有待上线规则合并泛化',
                                                  rule_type='CR', sample_type='Total', target='mob3_dpd_30_act')
