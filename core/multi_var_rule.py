import re
import itertools
import datetime
import numpy as np
import pandas as pd
from sklearn.tree import DecisionTreeRegressor
from core.utils import extract_tree_rules, get_appropriate_model_params


class MultiVarRule:
    """
    多维度策略开发
    """

    def __init__(self, data, var_dict, final_model_var_num, sample_range, sample_type_target, target_ripe,
                 target_del_col, sample_type=None, sample_type_col=None, num_combination=3, fpd_random=0.1,
                 dpd_random=0.1, need_remove_na_row=True, sample_multiple=3, tree_depth=2, impute=None,
                 prob_threshold=0.5, start=1, ana_people='fzp'):
        """
        :param data:                建模数据
        :param var_dict:            变量数据字典
        :param final_model_var_num: 最终建模变量数
        :param sample_range:        分析样本的时间区间
        :param sample_type_target:  分析的样本类型对应的目标字段
        :param target_ripe:         目标字段对应的是否成熟标签
        :param target_del_col:      在分析某个目标字段时需要删除的无用变量
        :param sample_type:         分析的样本类型，列表格式
        :param sample_type_col:     样本类型标签所在的字段，字典格式
        :param num_combination:     每次取K个变量进行随机组合构建决策树
        :param fpd_random:          如果建模的目标字段为fpd_N_act，假如变量有1000种组合方式，则从随机抽取1000*fpd_random 种组合进行建模,因为组合方式太大，很多情况下组合的规则接近，所以进行组合数限制
        :param dpd_random:          如果建模的目标字段为mob_dpd_N_act，假如变量有1000种组合方式，则从随机抽取1000*dpd_random 种组合进行建模
        :param need_remove_na_row:  是否剔除有空值的行进行建模
        :param sample_multiple:     对训练集样本进行抽样，sample_cnt为好样本是坏样本的多少倍
        :param tree_depth:          决策树最大深度,理论上决策树的最大深度为log2(建模样本量),深度取值越大决策树越复杂,建议取值2-4
        :param impute:             缺失值填充方法
        :param prob_threshold:      筛选Bad_rate>prob_threshold的多维度规则。若建模样本bad_rate为a，通常取prob_threshold>=3*a，即Lift>=3
        :param start:               输出规则开始编号
        :param ana_people:          分析人，在输出决策树规则序号时候，从序号中能够识别出分析人是谁
        :return:                    决策树规则抽取和解析后的结果
        """
        self.data = data
        self.var_dict = var_dict
        self.final_model_var_num = final_model_var_num
        self.sample_range = sample_range
        self.sample_type = ['Total'] if sample_type is None else sample_type
        self.sample_type_col = dict() if sample_type_col is None else sample_type_col
        self.sample_type_target = sample_type_target
        self.target_ripe = target_ripe
        self.target_del_col = target_del_col
        self.num_combination = num_combination
        self.fpd_random = fpd_random
        self.dpd_random = dpd_random
        self.need_remove_na_row = need_remove_na_row
        self.sample_multiple = sample_multiple
        self.tree_depth = tree_depth
        self.impute = impute
        self.prob_threshold = prob_threshold
        self.start = start
        self.ana_people = ana_people

    def tree_rules_all_fun(self):
        """
        1. 批量化自动化生成决策树并对生成的决策树进行规则抽取函数
        """
        rules_dict = dict()
        rule_seq = 1
        for sample_type_sub in self.sample_type:
            if '其他' in sample_type_sub:
                model_data = self.data[self.data[self.sample_type_col[sample_type_sub][0]].map(
                    lambda x: str(x) not in self.sample_type_col[sample_type_sub][1])]
            elif 'Total' in sample_type_sub:
                model_data = self.data
            else:
                model_data = self.data[
                    self.data[self.sample_type_col[sample_type_sub][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type_sub][1])]
            print(f'正在分析的样本类型为： {sample_type_sub} 样本量：{len(model_data)}')
            for target_sub in self.sample_type_target[sample_type_sub]:
                # 获取目标字段对应的成熟样本
                model_data1 = model_data[model_data[self.target_ripe[target_sub][0]] == 1]
                model_data1 = model_data1.drop(labels=self.target_del_col[target_sub], axis=1)
                if len(model_data1[model_data1[target_sub] == 1]) <= 30:
                    print(
                        f'{sample_type_sub} {target_sub} 坏样本量： {len(model_data1[model_data1[target_sub] == 1])} 不建议继续建模')
                    continue
                # 基于样本组合和随机数进行决策树批量生成
                # 从所有变量中选取num_combination个，比如一共15个变量，全部就是C(15, num_combination)种组合
                for i in itertools.combinations(range(model_data1.shape[1] - 1), self.num_combination):
                    if target_sub == 'fpd_30_act':
                        random_value = self.fpd_random
                    else:
                        random_value = self.dpd_random
                    if np.random.rand(1)[0] <= random_value:
                        var_list = list(i)
                        var_list.append(model_data1.shape[1] - 1)
                        model_data2 = model_data1.iloc[:, var_list]
                        if len(model_data2) < 50:
                            print(f'在数据排列组合阶段，有异常情况出现，请进行检查{set(i)}')
                            break
                        if target_sub not in model_data2.columns:
                            continue
                        if self.need_remove_na_row:
                            model_data2 = model_data2.dropna()
                        else:
                            col_name = model_data2.columns
                            model_data2 = pd.DataFrame(self.impute.fit_transform(model_data2))
                            model_data2.columns = col_name
                        # 决策树建模好坏样本抽样
                        model_data3 = None
                        try:
                            df01 = model_data2[model_data2[target_sub] == 1]
                            df02 = model_data2[model_data2[target_sub] == 0].sample(n=len(df01) * self.sample_multiple,
                                                                                    replace=False)
                            model_data3 = pd.concat([df01, df02])
                            print(f'{sample_type_sub} {target_sub} 建模样本量 {len(model_data3)} 坏样本量：{len(df01)}')
                            print(model_data3.columns.tolist())
                            min_samples_split, min_samples_leaf = get_appropriate_model_params(model_data3.shape[0],
                                                                                               target_sub)
                            dtree = DecisionTreeRegressor(max_depth=self.tree_depth, min_samples_leaf=min_samples_leaf,
                                                          min_samples_split=min_samples_split)
                            dtree.fit(model_data3[model_data3.columns.tolist()[:-1]],
                                      model_data3[model_data3.columns.tolist()[-1:][0]])
                            # 决策树规则抽取和解析
                            rule_list = extract_tree_rules(tree=dtree, feature_names=model_data3.columns.tolist()[:-1])
                            rules_dict[str(rule_seq)] = [sample_type_sub, target_sub, rule_list]
                            rule_seq += 1
                        except:
                            print(f'{str(model_data3.columns.tolist())} 无法生成组合规则')
        return rules_dict

    def get_tree_rule_result(self):
        """
        2. 决策树规则结果
        """
        # **********step1:决策树规则进一步解析**********
        start = self.start
        rules_dict = self.tree_rules_all_fun()
        tree_rule_df = pd.DataFrame(columns=['Ana_Date', 'Seq', 'Tree_Seq', 'Sample_Range', 'Rule_Category',
                                             'Rule_Type', 'Sample_Type', 'Rule_Name', 'Target', 'Rules',
                                             'Bad_Rate'])

        for i in rules_dict.keys():
            tree_a = f'{self.ana_people}_tree_{i}'
            type_a = rules_dict[i][0]
            target_b = rules_dict[i][1]
            for j in rules_dict[i][2]:
                tmp = dict()
                rule = j.split(' bad_rate:')[0]
                bad_rate = j.split(' bad_rate:')[1]
                tmp['Ana_Date'] = datetime.datetime.strftime(datetime.datetime.now(), '%Y-%m-%d')
                tmp['Seq'] = start
                tmp['Tree_Seq'] = tree_a
                tmp['Sample_Range'] = self.sample_range
                tmp['Rule_Category'] = 'Multi_Rule' if 'and' in j else 'Single_Rule'
                tmp['Rule_Type'] = 'FR' if 'fpd' in target_b else 'CR'
                tmp['Sample_Type'] = type_a
                tmp['Rule_Name'] = f"{tmp['Rule_Category']}_{self.ana_people}{start}"
                tmp['Target'] = target_b
                tmp['Rules'] = rule
                tmp['Bad_Rate'] = float(bad_rate.strip())
                tmp = pd.DataFrame.from_dict(tmp, orient='index').T
                tree_rule_df = tree_rule_df.append(tmp)
                print(f'正在解析第：{start} 个规则：{j}')
                start += 1

        # **********step2:决策树规则解析和筛选：包含bad_rate筛选、变量中文名匹配、规则合并去重**********
        # 6. 自动筛选效果好的多维度规则
        tree_rule_df_01 = tree_rule_df[
            (tree_rule_df['Bad_Rate'] >= self.prob_threshold) & (tree_rule_df['Rule_Category'] == 'Multi_Rule')]

        # 为规则中用到的变量匹配中文名，增加解析规则的可读性
        pattern = re.compile('<|<=|>|>=')
        tree_rule_df_02 = pd.DataFrame(columns=['Ana_Date', 'Seq', 'Tree_Seq', 'Sample_Range', 'Model_Parameter',
                                                'Rule_Category', 'Rule_Type', 'Sample_Type', 'Target', 'Rule_Name',
                                                'Var', 'Description', 'Direction', 'Threshold', 'Bad_Rate',
                                                'If_Choose'])

        for row in tree_rule_df_01.iterrows():
            rule = row[1]['Rules']
            ana_date = row[1]['Ana_Date']
            seq = row[1]['Seq']
            tree_seq = row[1]['Tree_Seq']
            sample_range = row[1]['Sample_Range']
            rule_category = row[1]['Rule_Category']
            rule_type = row[1]['Rule_Type']
            sample_type = row[1]['Sample_Type']
            rule_name = row[1]['Rule_Name']
            target = row[1]['Target']
            sample_bad_rate = row[1]['Bad_Rate']
            split_rule = rule.split(' and ')
            for name in split_rule:
                print(name)
                tmp = dict()
                name = name.strip()
                try:
                    index_1 = pattern.search(name).span()
                    direction_index = pattern.search(name, index_1[1]).span()
                except:
                    direction_index = pattern.search(name).span()
                tmp['Ana_Date'] = ana_date
                tmp['Seq'] = seq
                tmp['Tree_Seq'] = tree_seq
                tmp['Sample_Range'] = sample_range
                tmp[
                    'Model_Parameter'] = f'good:bad={self.sample_multiple}:1; model_var_cnt:{self.num_combination}; tree_depth:{self.tree_depth}'
                tmp['Rule_Category'] = rule_category
                tmp['Rule_Type'] = rule_type
                tmp['Sample_Type'] = sample_type
                tmp['Var'] = name[:direction_index[0]]
                var = tmp['Var']
                tmp['Description'] = self.var_dict['变量描述'][self.var_dict['变量名'] == var].values[0] if len(
                    self.var_dict[self.var_dict['变量名'] == var]) > 0 else '其他'
                tmp['Rule_Name'] = rule_name
                tmp['Target'] = target
                tmp['Direction'] = name[direction_index[0]:direction_index[1] + 1] if name[direction_index[0]:
                                                                                           direction_index[1] + 1] in [
                                                                                          '>=', '<='] else \
                    name[direction_index[0]:direction_index[1]]
                tmp['Threshold'] = float(
                    name[(direction_index[1] + 1):] if tmp['Direction'] in ['>=', '<='] else name[direction_index[1]:])
                tmp['Bad_Rate'] = round(sample_bad_rate, 4)
                tmp['If_Choose'] = ' '
                tmp = pd.DataFrame.from_dict(tmp, orient='index').T
                tree_rule_df_02 = tree_rule_df_02.append(tmp)

        # 规则合并去重，删除重复的规则
        for i in tree_rule_df_02['Seq'].unique():
            rule = tree_rule_df_02[tree_rule_df_02['Seq'] == i]
            for row in rule[['Var', 'Direction']].drop_duplicates().iterrows():
                rule1 = rule[(rule['Var'] == row[1][0]) & (rule['Direction'] == row[1][1])]
                if len(rule1) > 1:
                    if '>' in rule1['Direction'].tolist()[0]:
                        tree_rule_df_02['Threshold'][
                            (tree_rule_df_02['Seq'] == i) & (tree_rule_df_02['Var'] == row[1][0]) & (
                                    tree_rule_df_02['Direction'] == row[1][1])] = rule1['Threshold'].max()
                    else:
                        tree_rule_df_02['Threshold'][
                            (tree_rule_df_02['Seq'] == i) & (tree_rule_df_02['Var'] == row[1][0]) & (
                                    tree_rule_df_02['Direction'] == row[1][1])] = rule1['Threshold'].min()
        tree_rule_df_03 = tree_rule_df_02.drop_duplicates()

        # 决策树生成的规则中可能会包含单维度规则，将单维度规则进行识别和标注
        tree_rule_df_03['If_Single_Var_Rule'] = 'N'

        for i in tree_rule_df_03['Seq'].unique():
            rule1 = tree_rule_df_03[tree_rule_df_03['Seq'] == i]
            if len(rule1) == 1:
                tree_rule_df_03.loc[tree_rule_df_03['Seq'] == i, 'If_Single_Var_Rule'] = 'Y'

        # **********step3:最终准备泛化的决策树多维度规则，包含单维度规则剔除等步骤**********
        tree_rule_df_04 = tree_rule_df_03[tree_rule_df_03['If_Single_Var_Rule'] == 'N']
        del tree_rule_df_04['If_Single_Var_Rule']

        # **********step4:多维度策略分析结果统计和汇总**********
        tree_summary = pd.DataFrame(
            columns=['样本类型', '坏客户定义', '建模变量数', '决策树数量', '抽取规则数', '单规则数', '多规则数',
                     '单规则占比', '多规则占比', '最终筛选泛化多规则数', '最终筛选泛化多规则占比',
                     '最终筛选泛化多规则占多规则之比'])

        for row in tree_rule_df[['Sample_Type', 'Target']].drop_duplicates().iterrows():
            tmp = {}
            st_ls = row[1]['Sample_Type']
            t_ls = row[1]['Target']
            df_ls = tree_rule_df[(tree_rule_df['Sample_Type'] == st_ls) & (tree_rule_df['Target'] == t_ls)]
            df_ls_03 = tree_rule_df_03[(tree_rule_df_03['Sample_Type'] == st_ls) & (tree_rule_df_03['Target'] == t_ls)]
            df_ls_04 = tree_rule_df_04[(tree_rule_df_04['Sample_Type'] == st_ls) & (tree_rule_df_04['Target'] == t_ls)]
            tmp['样本类型'] = st_ls
            tmp['坏客户定义'] = t_ls
            tmp['建模变量数'] = self.final_model_var_num
            tmp['决策树数量'] = len(df_ls['Tree_Seq'].unique())
            tmp['抽取规则数'] = len(df_ls['Seq'].unique())
            tmp['单规则数'] = len(df_ls[df_ls['Rule_Category'] == 'Single_Rule']) + \
                              len(df_ls_03[df_ls_03['If_Single_Var_Rule'] == 'Y']['Seq'].unique())
            tmp['多规则数'] = len(df_ls[df_ls['Rule_Category'] == 'Multi_Rule']) - \
                              len(df_ls_03[df_ls_03['If_Single_Var_Rule'] == 'Y']['Seq'].unique())
            tmp['单规则占比'] = tmp['单规则数'] / tmp['抽取规则数'] if tmp['抽取规则数'] > 0 else None
            tmp['多规则占比'] = tmp['多规则数'] / tmp['抽取规则数'] if tmp['抽取规则数'] > 0 else None
            tmp['最终筛选泛化多规则数'] = len(df_ls_04['Seq'].unique())
            tmp['最终筛选泛化多规则占比'] = tmp['最终筛选泛化多规则数'] / tmp['抽取规则数'] if tmp[
                                                                                                   '抽取规则数'] > 0 else None
            tmp['最终筛选泛化多规则占多规则之比'] = tmp['最终筛选泛化多规则数'] / tmp['多规则数'] if tmp[
                                                                                                         '多规则数'] > 0 else None
            tmp = pd.DataFrame.from_dict(tmp, orient='index').T
            tree_summary = tree_summary.append(tmp)

        tree_summary = tree_summary.reset_index(drop=True)
        sp = tree_summary.sum().tolist()[3:-5]
        sp2 = tree_summary.sum().tolist()[9]
        k1 = ['总计'] + [''] * 2 + sp + [sp[2] / sp[1]] + [sp[3] / sp[1]] + [sp2] + [sp2 / sp[1]] + [sp2 / sp[3]]
        tree_summary.loc[len(tree_summary)] = k1
        return tree_rule_df, tree_rule_df_04, tree_summary
