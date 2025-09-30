import pandas as pd
import numpy as np
import datetime
import re


class SingleVarRule:
    """
    单维度策略开发
    """

    def __init__(self, my_data, var_dict, sample_range, sample_type_target, target_ripe, target_del_col,
                 target_min_rate,
                 sample_type_lift, seq=1, sample_type='Total', sample_type_col=None,
                 sub_div_bin=0.1, min_num=40, hit_num=30, method='best', num_of_split=25,
                 bad_name='#Bad', good_name='#Good', ana_people='fzp'):
        """
        :param my_data:            需要分析的数据框
        :param var_dict:           变量数据字典
        :param sample_range:       样本区间
        :param sample_type_target: 测算不同样本类型时对应要分析的目标字段
        :param target_ripe:        获取目标字段对应的是否成熟标签
        :param target_del_col:     筛选完样本后，最终应只剩下待测算变量和目标字段，目标字段在最后一列。该参数表示删除不需要用到的字段
        :param target_min_rate:    不同目标字段对应的分箱中，每箱最小占比；备注：其实是每箱最高占比
        :param sample_type_lift:   规则阈值确定后，筛选的样本要满足的最小lift，不同目标字段，可设置不同的lift，基于lift衡量规则效果
        :param seq:                分析变量从seq开始计数
        :param sample_type:        分析的样本类型，列表格式
        :param sample_type_col:    若测算样本是全量样本（Total），则不需要配置该参数，否则需配置该参数，指名样本类型从哪个字段获取如何获取
        :param sub_div_bin:        头部和尾部需要精细化分析的样本占比（比如5%，表示首尾5%的样本需要精细化分箱分析）
        :param min_num:            每箱最小样本数
        :param hit_num:            虽然设置了min_num参数，但是因为数据分布不均匀，筛选出来的分箱样本量可能会小于min_num。虽然最终的分箱满足其他预设的各种条件，如Lift表现较好，但是若样本量太少不满足大数定律也是不建议作为规则使用的，hit_num参数就是在min_num参数的基础上，对筛选规则触碰样本进行强制限制，小于该值不筛选该规则
        :param method:             分箱方法，best 根据业务逻辑分箱；equal_freq 等频率分箱；equal_len等宽分箱
        :param num_of_split:       分箱个数
        :param bad_name:           坏样本个数列名
        :param good_name:          好样本个数列名
        :param ana_people:         分析人
        """
        self.my_data = my_data
        self.var_dict = var_dict
        self.sample_range = sample_range
        self.sample_type_target = sample_type_target
        self.target_ripe = target_ripe
        self.target_del_col = target_del_col
        self.target_min_rate = target_min_rate
        self.sample_type_lift = sample_type_lift
        self.seq = seq
        self.sample_type = [sample_type] if not isinstance(sample_type, list) else sample_type
        self.sample_type_col = sample_type_col
        self.sub_div_bin = sub_div_bin
        self.min_num = min_num
        self.hit_num = hit_num
        self.method = method
        self.num_of_split = num_of_split
        self.bad_name = bad_name
        self.good_name = good_name
        self.ana_people = ana_people

    def describe_stat_ana(self):
        """
        1.变量描述性统计分析函数
        :return:                   变量的描述性统计分析结果
        """
        seq = self.seq
        col_seq = ['序号', '分析时间', '样本类型', '坏客户定义', '变量英文名', '变量中文名', '样本区间',
                   '%Bad_Rate(不含缺失值)', '%Bad_Rate(包含缺失值)',
                   '总样本量', '坏样本量', '缺失量', '缺失率', '变量取值数（包含缺失值）', '变量取值数（不含缺失值）',
                   '单一值最大占比的变量值', '单一值最大占比的样本量',
                   '单一值最大占比', '单一值第二大占比的变量值', '单一值第二大占比的样本量', '单一值第二大占比',
                   '单一值第三大占比的变量值', '单一值第三大占比的样本量',
                   '单一值第三大占比', '单一值前二大占比的总样本量', '单一值前二大占比总和',
                   '单一值前三大占比的总样本量',
                   '单一值前三大占比总和',
                   '最大值', '最大值数量', '最大值占比', '最小值', '最小值数量', '最小值占比', '平均值', '下四分位数',
                   '中位数', '上四分位数',
                   '标准差', '离散系数', '标签1']
        var_detail = pd.DataFrame(columns=col_seq)
        for sample_type_sub in self.sample_type:
            print('正在分析的样本类型为：', sample_type_sub)
            if '其他' in sample_type_sub:
                describe_data = self.my_data[self.my_data[self.sample_type_col[sample_type_sub][0]].map(
                    lambda x: str(x) not in self.sample_type_col[sample_type_sub][1])]
            elif 'Total' in sample_type_sub:
                describe_data = self.my_data
            else:
                describe_data = self.my_data[self.my_data[self.sample_type_col[sample_type_sub][0]].map(
                    lambda x: str(x) in self.sample_type_col[sample_type_sub][1])]
            target = self.sample_type_target[sample_type_sub]
            for target_sub in target:
                print("分析的目标字段为：", target_sub)
                mydata1 = describe_data[describe_data[self.target_ripe[target_sub][0]] == 1]  ##获取成熟样本
                mydata1 = mydata1.drop(labels=self.target_del_col[target_sub], axis=1)
                for var in mydata1.columns[:-1]:
                    print('正在分析的变量为:', var)
                    seq1 = self.ana_people + str(seq)
                    ana_time = datetime.datetime.strftime(datetime.datetime.now(), '%Y-%m-%d')
                    sample_des = sample_type_sub
                    var_english_name = var
                    var_chinese_name = self.var_dict['变量描述'][self.var_dict['变量名'] == var].values[0] if len(
                        self.var_dict[self.var_dict['变量名'] == var]) > 0 else var
                    bad_define = target_sub
                    # 计算bad_rate,包含和不包含缺失值
                    data_nona = mydata1[[var, target_sub]].dropna()
                    data_with_na = mydata1[[var, target_sub]]
                    bad_rate_nona = data_nona[target_sub].value_counts(normalize=True)[1] if \
                        len(data_nona[target_sub].value_counts(normalize=True)) > 1 else 0
                    bad_rate_with_na = data_with_na[target_sub].value_counts(normalize=True)[1]
                    total_cnt = len(data_with_na)
                    bad_cnt = len(mydata1[mydata1[target_sub] == 1])
                    na_cnt = sum(mydata1[var].isnull())
                    na_rate = na_cnt * 1.0 / total_cnt
                    unique_cnt_with_na = len(data_with_na[var].unique())
                    unique_cnt_nona = len(data_nona[var].unique())
                    ####前3大占比值分析
                    first_info_rate = data_with_na[var].value_counts(dropna=False, normalize=True).sort_values(
                        ascending=False)
                    first_info_cnt = data_with_na[var].value_counts(dropna=False).sort_values(ascending=False)
                    max_cnt_value = first_info_rate.index[0]
                    max_cnt_value_num = first_info_cnt.tolist()[0]
                    max_cnt_value_rate = first_info_rate.max()
                    second_cnt_value = first_info_rate.index[1] if len(first_info_rate) > 1 else np.nan
                    second_cnt_value_num = first_info_cnt.tolist()[1] if len(first_info_cnt) > 1 else np.nan
                    second_cnt_value_rate = first_info_rate.tolist()[1] if len(first_info_rate) > 1 else np.nan
                    second_cnt_value_rate_01 = first_info_rate.tolist()[1] if len(first_info_rate) > 1 else np.nan
                    third_cnt_value = first_info_rate.index[2] if len(first_info_rate) > 2 else np.nan
                    third_cnt_value_num = first_info_cnt.tolist()[2] if len(first_info_cnt) > 2 else np.nan
                    third_cnt_value_rate = first_info_rate.tolist()[2] if len(first_info_rate) > 2 else np.nan
                    third_cnt_value_rate_01 = first_info_rate.tolist()[2] if len(first_info_rate) > 2 else np.nan
                    var_max_cnt_value_12num = np.nansum([max_cnt_value_num, second_cnt_value_num])
                    var_max_cnt_value_12rate = np.nansum([first_info_rate.tolist()[0], second_cnt_value_rate_01])
                    var_max_cnt_value_123num = np.nansum([max_cnt_value_num, second_cnt_value_num, third_cnt_value_num])
                    var_max_cnt_value_123rate = np.nansum(
                        [first_info_rate.tolist()[0], second_cnt_value_rate_01, third_cnt_value_rate_01])
                    max_value = data_nona[var].max()
                    max_value_num = len(data_nona[data_nona[var] == max_value])
                    max_value_rate = max_value_num / total_cnt
                    min_value = data_nona[var].min()
                    min_value_num = len(data_nona[data_nona[var] == min_value])
                    min_value_rate = min_value_num / total_cnt
                    mean_value = data_nona[var].mean()
                    q1_value = np.percentile(data_nona[var], 25) if len(data_nona) > 0 else np.nan
                    median_value = data_nona[var].median()
                    q3_value = np.percentile(data_nona[var], 75) if len(data_nona) > 0 else np.nan
                    std_value = np.std(data_nona[var])
                    cv = std_value / mean_value if mean_value != 0 else 0
                    top_1_2_rate = np.nansum([first_info_rate.tolist()[0], second_cnt_value_rate_01])
                    if (top_1_2_rate < 0.999) & (unique_cnt_with_na >= 2):
                        if_trigger_choose = 'Y'
                    else:
                        if_trigger_choose = 'N'
                    sum_info = [seq1, ana_time, sample_des, bad_define, var_english_name, var_chinese_name,
                                self.sample_range,
                                bad_rate_nona, bad_rate_with_na, total_cnt, bad_cnt, na_cnt, na_rate,
                                unique_cnt_with_na,
                                unique_cnt_nona, max_cnt_value, max_cnt_value_num, max_cnt_value_rate, second_cnt_value,
                                second_cnt_value_num, second_cnt_value_rate, third_cnt_value, third_cnt_value_num,
                                third_cnt_value_rate, var_max_cnt_value_12num, var_max_cnt_value_12rate,
                                var_max_cnt_value_123num,
                                var_max_cnt_value_123rate, max_value, max_value_num, max_value_rate, min_value,
                                min_value_num, min_value_rate, mean_value, q1_value, median_value, q3_value,
                                std_value, cv, if_trigger_choose]
                    sum_info01 = pd.DataFrame(sum_info, index=col_seq).T
                    var_detail = var_detail.append(sum_info01, ignore_index=True)
                    seq += 1
        return var_detail

    def group_by_var_value(self, data, flag_name, factor_name, discrete_list=None):
        """
        计算变量每一种取值、每一种指标取值下好样本的个数、坏样本的个数
        :param data:            要分析的数据集
        :param flag_name:       要分析的目标字段
        :param factor_name:     要分析的变量
        :param discrete_list:   分类变量列表
        :return:                变量每一种取值、每一种指标取值下好样本的个数、坏样本的个数
        """
        if len(data) == 0:
            return pd.DataFrame()
        regroup1 = data.groupby([factor_name])[flag_name].count()
        regroup2 = data.groupby([factor_name])[flag_name].sum()
        data1 = pd.DataFrame({self.good_name: regroup1 - regroup2, self.bad_name: regroup2}).reset_index()
        good = float(sum(data1[self.good_name]))
        bad = float(sum(data1[self.bad_name]))
        total = good + bad
        data1['%Bad_Rate'] = data1[self.bad_name] / (data1[self.bad_name] + data1[self.good_name])
        data1['#Obs'] = (data1[self.good_name] + data1[self.bad_name])
        data1['%Obs'] = (data1[self.good_name] + data1[self.bad_name]) / total
        data1['%Cum_Obs'] = np.cumsum(data1['%Obs'])
        data1['%Opps_Cum_Obs'] = (1 - np.cumsum(data1['%Obs'])) + data1['%Obs']
        discrete_list = [] if discrete_list is None else discrete_list
        if factor_name not in discrete_list:
            # 其实没必要排序，上面的group by已经排序了，如果再次排序则会导致%Cum_Obs和%Opps_Cum_Obs有误
            data1 = data1.sort_values(by=[factor_name], ascending=True)
            data1['Char_Type'] = 'numeric'
        else:
            data1 = data1.sort_values(by=['%Bad_Rate'], ascending=True)
            data1['Char_Type'] = 'non-numeric'
        data1 = data1.reset_index(drop=True)
        return data1

    def get_na_bin(self, data, flag_name, factor_name):
        """
        获取缺失值分箱
        :param data:               要分析的数据集
        :param flag_name:          要分析的目标字段
        :param factor_name:        要分析的变量列名
        :return:                   缺失值分箱
        """
        data = data[(data[factor_name].isnull())]
        bad_cnt = data[flag_name].sum()
        tn = len(data[data[flag_name].notnull()])
        na_df = pd.DataFrame([["缺失值", tn - bad_cnt, bad_cnt]], columns=[factor_name, self.good_name, self.bad_name])
        return na_df

    def unsupervised_split_bin(self, data, factor_name):
        """
        2.1 变量分箱函数
        无监督分箱
        :param factor_name:           需要分箱的变量。仅限数值型。
        :return:                      分箱索引或分箱临界点
        """
        df = data[~data[factor_name].isnull()]
        if self.method == 'equal_freq':
            n = np.int(df.shape[0] / self.num_of_split)
            split_point_index = [i * n for i in range(1, self.num_of_split)]
            raw_values = sorted(list(df[factor_name]))
            split_point = [raw_values[i] for i in split_point_index]
            split_point = sorted(list(set(split_point)))
            return split_point
        if self.method == 'equal_len':
            var_max, var_min = max(df[factor_name]), min(df[factor_name])
            interval_len = (var_max - var_min) * 1.0 / self.num_of_split
            split_point = [var_min + i * interval_len for i in range(1, self.num_of_split)]
            return split_point

    @staticmethod
    def get_str(x):
        """
        将数字转为字符串
        """
        if type(x) in [float, np.float64, np.float16, np.float32]:
            return '{0:.17}'.format(x)
        elif type(x) in [int, np.int8, np.int16, np.int32, np.int64]:
            return str(x)
        else:
            try:
                return str(x)
            except:
                return x

    def important_bin_calculate(self, data_df, na_df, factor_name, knots_list, if_sort=False):
        """
        根据切分点获得指标的分组结果
        :param data_df:         转换后的数据框
        :param na_df:           要分析的目标字段
        :param factor_name:     指标列名
        :param knots_list:      最佳分组点集合
        :param if_sort:         是否需要对指标的分组结果进行排序
        :return:                根据切分点获得指标的分组结果
        """
        flag = data_df['Char_Type'].max()
        temp_df_list = []
        bin_list = []
        for i in range(1, len(knots_list)):
            if i == 1:
                temp_df_list.append(data_df.loc[knots_list[i - 1]:knots_list[i]])
                if flag == 'numeric':
                    bin_list.append('(-inf, ' + self.get_str(data_df[factor_name][knots_list[i]]) + ']')
                else:
                    bin_list.append(list(data_df[factor_name])[knots_list[i - 1]:knots_list[i] + 1])
            else:
                temp_df_list.append(data_df.loc[knots_list[i - 1] + 1:knots_list[i]])
                # 如果是单个值作为一箱，则取[var]，
                # 如果是最后一箱，则取(var, inf)
                # 如果是其他情况，则取(var1, var2]
                if flag == 'numeric':
                    if knots_list[i - 1] + 1 == knots_list[i]:
                        bin_list.append('[' + self.get_str(data_df[factor_name][knots_list[i]]) + ']')
                    elif i == len(knots_list) - 1:
                        bin_list.append('(' + self.get_str(data_df[factor_name][knots_list[i - 1]]) + ', inf)')
                    else:
                        bin_list.append(
                            '(' + self.get_str(
                                data_df[factor_name][knots_list[i - 1]]) + ', ' + self.get_str(
                                data_df[factor_name][knots_list[i]]) + ']')
                else:
                    bin_list.append(list(data_df[factor_name])[knots_list[i - 1] + 1:knots_list[i] + 1])
        if len(knots_list) == 2:
            bin_list = ['(-inf, inf)']
        if len(na_df) != 0:
            na_good = sum(na_df[self.good_name])
            na_bad = sum(na_df[self.bad_name])
            total_good = sum(data_df[self.good_name]) + na_good
            total_bad = sum(data_df[self.bad_name]) + na_bad
            temp_df_list.append(na_df)
            bin_list.append("缺失值")
        else:
            na_good = 0
            na_bad = 0
            total_good = sum(data_df[self.good_name])
            total_bad = sum(data_df[self.bad_name])
        good_list = list(map(lambda x: sum(x[self.good_name]), temp_df_list))
        bad_list = list(map(lambda x: sum(x[self.bad_name]), temp_df_list))
        good_percent_series = pd.Series(list(map(lambda x: float(sum(x[self.good_name])) / total_good, temp_df_list)))
        bad_percent_series = pd.Series(list(map(lambda x: float(sum(x[self.bad_name])) / total_bad, temp_df_list)))
        woe_list = list(np.log(good_percent_series / bad_percent_series))
        iv_list = list((good_percent_series - bad_percent_series) * np.log(good_percent_series / bad_percent_series))
        total_list = list(map(lambda x: sum(x[self.good_name]) + sum(x[self.bad_name]), temp_df_list))
        bin_rate_list = list(
            map(lambda x: float(sum(x[self.good_name]) + sum(x[self.bad_name])) / (total_good + total_bad),
                temp_df_list))
        non_na_indicator = pd.DataFrame({'Bin': bin_list,
                                         '#Obs': total_list,
                                         '#Good': good_list,
                                         '#Bad': bad_list,
                                         'IV(bin)': iv_list,
                                         'WOE': woe_list,
                                         '%Obs': bin_rate_list})
        l = ['Bin', '#Obs', '%Obs', '#Cum_Obs', '%Cum_Obs', '#Good', '%Good', '#Cum_Good', '%Cum_Good',
             '#Bad', '%Bad', '#Cum_Bad', '%Cum_Bad', '%Bad_Rate', 'WOE', 'IV(bin)', 'IV(total)', 'Odds1', 'Odds2',
             'Lift']
        result_indicator = non_na_indicator.reset_index(drop=True)
        result_indicator = result_indicator[result_indicator['Bin'] != 'NA']
        if if_sort:
            result_indicator = result_indicator.sort_index(ascending=False).reset_index()
        result_indicator['%Cumulative_Bad_Rate'] = np.cumsum(result_indicator['#Bad']) / np.cumsum(
            result_indicator['#Obs'])
        result_indicator['WOE'] = result_indicator['WOE'].map(lambda x: 0 if x in [np.inf, -np.inf] else x)
        result_indicator['IV(bin)'] = result_indicator['IV(bin)'].map(lambda x: 0 if x in [np.inf, -np.inf] else x)
        result_indicator['#Cum_Obs'] = np.cumsum(result_indicator['#Obs'])
        result_indicator['%Cum_Obs'] = np.cumsum(result_indicator['%Obs'])
        result_indicator['%Good'] = result_indicator['#Good'] / sum(result_indicator['#Good'])
        result_indicator['#Cum_Good'] = np.cumsum(result_indicator['#Good'])
        result_indicator['%Cum_Good'] = result_indicator['#Cum_Good'] / sum(result_indicator['#Good'])
        result_indicator['%Bad'] = result_indicator['#Bad'] / sum(result_indicator['#Bad'])
        result_indicator['#Cum_Bad'] = np.cumsum(result_indicator['#Bad'])
        result_indicator['%Cum_Bad'] = result_indicator['#Cum_Bad'] / sum(result_indicator['#Bad'])
        result_indicator['%Bad_Rate'] = result_indicator['#Bad'] / result_indicator['#Obs']
        result_indicator['IV(total)'] = np.cumsum(result_indicator['IV(bin)'])

        # Odds1：优势比，对于非缺失样本分箱，(当前及之前所有分箱对应的坏样本量/好样本量)/(当前及之后所有分箱对应的坏样本量/好样本量)
        # Odds2：与Odds1互为倒数
        if len(na_df) != 0:
            result_indicator_1 = result_indicator[result_indicator['Bin'] != '缺失值']
            result_indicator['Odds1'] = ((result_indicator_1['#Cum_Bad'] / result_indicator_1['#Cum_Good']) / (
                    (total_bad - na_bad - result_indicator_1['#Cum_Bad']) / (
                    total_good - na_good - result_indicator_1['#Cum_Good']))).tolist() + [np.nan]
            result_indicator['Odds2'] = [np.nan] + list(1 / result_indicator['Odds1'])[0:-2] + [np.nan]
        else:
            result_indicator['Odds1'] = (result_indicator['#Cum_Bad'] / result_indicator['#Cum_Good']) / (
                    (total_bad - result_indicator['#Cum_Bad']) / (total_good - result_indicator['#Cum_Good']))
            result_indicator['Odds2'] = [np.nan] + list(1 / result_indicator['Odds1'])[0:-1]
        result_indicator['Lift'] = result_indicator['%Bad_Rate'] / (
                sum(result_indicator['#Bad']) / (sum(result_indicator['#Obs'])))
        result_indicator = result_indicator.replace(np.inf, 0)
        return result_indicator[l]

    def get_bin_lift(self, data, flag_name, factor_name, min_rate=0.003):
        """
        2.2 变量分箱函数
        :param data:            要分析的数据集
        :param flag_name:       要分析的目标字段
        :param factor_name:     要分析的变量
        :param min_rate:        最小分箱占比
        :return:                分箱结果
        """
        k = self.group_by_var_value(data, flag_name, factor_name)
        k1 = self.get_na_bin(data, flag_name, factor_name)
        if len(k) == 0:
            print(flag_name, factor_name, ' have no value')
            return pd.DataFrame()
        if self.method == 'best':
            total = len(data[data[factor_name].notnull()])
            min_rate_act = max(self.min_num / total, min_rate)
            # knot是切分点
            knot_start = []
            obs_start = []
            knot_end = []
            obs_end = []
            # 首尾样本需要精细化分箱的箱数
            if self.sub_div_bin >= min_rate_act:
                end_cnt = int(self.sub_div_bin / min_rate_act)
            else:
                end_cnt = int(min_rate_act / self.sub_div_bin)
            # 分别从前往后，从后往前两个方向寻找最优切分点，主要原则是单箱占比不高于min_rate_act，头尾部占比不高于sub_div_bin
            for i in range(end_cnt):
                if len(knot_start) == 0:
                    tmp = k[k['%Cum_Obs'] >= min_rate_act].index.tolist()
                else:
                    tmp = k[k['%Cum_Obs'] >= min_rate_act + obs_start[-1]].index.tolist()
                if len(tmp) > 0:
                    # tmp[0]就是当前切分点对应的位置index
                    knot_start.append(tmp[0])
                    obs_start.append(k['%Cum_Obs'][tmp[0]])
            for i in range(end_cnt):
                if len(knot_end) == 0:
                    tmp = k[k['%Opps_Cum_Obs'] >= min_rate_act].index.tolist()
                else:
                    tmp = k[k['%Opps_Cum_Obs'] >= min_rate_act + obs_end[-1]].index.tolist()
                if len(tmp) > 0:
                    if tmp[-1] > 0:
                        knot_end.append(tmp[-1] - 1)
                        obs_end.append(k['%Opps_Cum_Obs'][tmp[-1] - 1])
            knot = sorted(list(set(knot_start + knot_end)))
            # 如果最后一个index在knot中，则不要，可能是为了使得最后一个区间为开区间
            if len(k) - 1 in knot:
                knot.remove(len(k) - 1)
            # 如果切分点大于15个，则只取14个
            if len(knot) > 15:
                knot = knot[0:7] + knot[-7:]
        else:
            knot_value = self.unsupervised_split_bin(data, factor_name)
            knot = [k[k[factor_name] == i].index[0] for i in knot_value]
        res1 = self.important_bin_calculate(k, k1, factor_name, [0] + knot + [len(k) - 1])
        return res1

    def select_best_lift(self, data, flag_name, factor_name, min_rate=0.003, min_lift=1.5):
        """
        3. 变量效果分析和筛选
        变量最佳切分点确定&变量效果分析和筛选  根据指标分组结果筛选出最优的odds和对应阈值
        :param data:                要分析的数据集
        :param flag_name:           要分析的目标字段
        :param factor_name:         指标列名
        :param min_rate:            头部和尾部最小分箱占比
        :param min_lift:            最小lift值
        :return:                    策略阈值及对应的触碰量、风险倍数、是否筛选等指标
        """
        bin_odd = self.get_bin_lift(data, flag_name, factor_name, min_rate)
        odd1 = bin_odd[bin_odd['%Cum_Obs'] < self.sub_div_bin]
        sp = list(bin_odd[bin_odd['Bin'] == '缺失值']['%Obs'].to_dict().values())[0]
        odd2 = bin_odd.loc[bin_odd[bin_odd['%Cum_Obs'] >= 1 - sp - self.sub_div_bin].index[1:]]
        dic = {'var_name': factor_name}
        max1 = odd1['Odds1'].max()
        max2 = odd2['Odds2'].max()
        if (np.isnan(max1)) and (np.isnan(max2)):
            print(factor_name + ' 未分箱成功或者非缺失值分箱中无坏样本，请关注')
            return dic
        elif (np.isnan(max1)) or (max1 <= max2):
            # 值越大，越坏
            max2 = odd2['Odds2'].max()
            max_index = odd2[odd2['Odds2'] == max2].index[0]
            dic['Odds'] = max2
            bin_detail = bin_odd['Bin'][max_index]
            if ',' not in bin_detail:
                max_index2 = max_index - 1
                bin_detail = bin_odd['Bin'][max_index2]
                print(bin_detail)
                if ',' not in bin_detail:
                    dic['Threshold'] = float(bin_detail.split(' ')[-1][1:-1])
                else:
                    dic['Threshold'] = float(bin_detail.split(' ')[-1][0:-1])
                print(dic['Threshold'])
                if len(str(dic['Threshold'])) == 0:
                    dic['Threshold'] = float(bin_odd['Bin'][max_index2].split(' ')[-1][1:-1])
            else:
                dic['Threshold'] = float(bin_detail.split(',')[0][1:])
            print(dic)
            dic['type'] = '>'
            bin_odd_1 = bin_odd[bin_odd['Bin'] != '缺失值']
            dic['#Obs'] = bin_odd_1['#Obs'][max_index:].sum()
            dic['%Obs'] = bin_odd_1['%Obs'][max_index:].sum()
            dic['#Bad'] = bin_odd_1['#Bad'][max_index:].sum()
            dic['%Bad_Rate'] = dic['#Bad'] / dic['#Obs']
            dic['Lift'] = dic['%Bad_Rate'] / (bin_odd['#Bad'].sum() / bin_odd['#Obs'].sum()) if (bin_odd['#Bad'].sum() /
                                                                                                 bin_odd[
                                                                                                     '#Obs'].sum()) > 0 else 0
            dic['Selected'] = 'Y' if (dic['Lift'] >= min_lift and dic['#Obs'] >= self.hit_num) else 'N'
        else:
            # 值越小，越坏
            max1 = odd1['Odds1'].max()
            max_index = odd1[odd1['Odds1'] == max1].index[0]
            dic['Odds'] = max1
            bin_detail = bin_odd['Bin'][max_index]
            if ',' not in bin_detail:
                dic['Threshold'] = float(bin_detail.split(' ')[-1][1:-1])
            else:
                dic['Threshold'] = float(bin_detail.split(',')[1][:-1])
            dic['type'] = '<='
            dic['#Obs'] = bin_odd['#Obs'][0:(max_index + 1)].sum()
            dic['%Obs'] = bin_odd['%Obs'][0:(max_index + 1)].sum()
            dic['#Bad'] = bin_odd['#Bad'][0:(max_index + 1)].sum()
            dic['%Bad_Rate'] = dic['#Bad'] / dic['#Obs']
            dic['Lift'] = dic['%Bad_Rate'] / (bin_odd['#Bad'].sum() / bin_odd['#Obs'].sum()) if (bin_odd['#Bad'].sum() /
                                                                                                 bin_odd[
                                                                                                     '#Obs'].sum()) > 0 else 0
            dic['Selected'] = 'Y' if (dic['Lift'] >= min_lift and dic['#Obs'] >= self.hit_num) else 'N'
        return dic

    def bin_result_summary(self):
        """
        规则效果分析和统计
        """
        bin_summary = pd.DataFrame(columns=['变量英文名', '样本类型', '坏客户定义', 'Threshold', 'type', '#Obs', '%Obs',
                                            '#Bad', '%Bin_Bad_Rate', 'Odds', 'Lift', '标签2'])
        for sample_type_sub in self.sample_type:
            print('正在分析的样本类型为：', sample_type_sub)
            if '其他' in sample_type_sub:
                describe_data = self.my_data[self.my_data[self.sample_type_col[sample_type_sub][0]].map(
                    lambda x: str(x) not in self.sample_type_col[sample_type_sub][1])]
            elif 'Total' in sample_type_sub:
                describe_data = self.my_data
            else:
                describe_data = self.my_data[self.my_data[self.sample_type_col[sample_type_sub][0]].map(
                    lambda x: str(x) in self.sample_type_col[sample_type_sub][1])]
            target = self.sample_type_target[sample_type_sub]
            for target_sub in target:
                print("分析的目标字段为：", target_sub)
                mydata1 = describe_data[describe_data[self.target_ripe[target_sub][0]] == 1]  ##获取成熟样本
                mydata1 = mydata1.drop(labels=self.target_del_col[target_sub], axis=1)
                min_rate = self.target_min_rate[target_sub][0]
                print(sample_type_sub, target_sub, '每箱最小占比：', min_rate, '数据量：', len(mydata1))
                for var in mydata1.columns[:-1]:
                    print('正在分析变量:', var)
                    try:
                        sample_bin = self.select_best_lift(data=mydata1, flag_name=target_sub, factor_name=var,
                                                           min_rate=min_rate,
                                                           min_lift=self.sample_type_lift[sample_type_sub][target_sub]
                                                           )
                        if len(sample_bin) <= 2:
                            cnt = mydata1[var].count()
                            data1 = mydata1[[var, target_sub]].dropna()
                            bad = len(data1[data1[target_sub] == 1])
                            bad_rate = bad / cnt
                            sample_bin = {'#Bad': bad, '#Obs': cnt, '%Bad_Rate': bad_rate, '%Obs': 1, 'Odds': 1,
                                          'Lift': 1, 'Threshold': 'NaN', 'type': 'NaN', 'var_name': var,
                                          'Selected': 'N'}
                    except:
                        cnt = mydata1[var].count()
                        data1 = mydata1[[var, target_sub]].dropna()
                        bad = len(data1[data1[target_sub] == 1])
                        bad_rate = bad / cnt
                        sample_bin = {'#Bad': bad, '#Obs': cnt, '%Bad_Rate': bad_rate, '%Obs': 1, 'Odds': 1,
                                      'Lift': 1, 'Threshold': 'NaN', 'type': 'NaN', 'var_name': var, 'Selected': 'N'}
                    sample_bin = pd.DataFrame.from_dict(sample_bin, orient='index').T
                    sample_bin['样本类型'] = sample_type_sub
                    sample_bin['坏客户定义'] = target_sub
                    sample_bin = sample_bin[
                        ['var_name', '样本类型', '坏客户定义', 'Threshold', 'type', '#Obs', '%Obs', '#Bad', '%Bad_Rate',
                         'Odds',
                         'Lift', 'Selected']]
                    sample_bin.rename(
                        columns={'%Bad_Rate': '%Bin_Bad_Rate', 'var_name': '变量英文名', 'Selected': '标签2'},
                        inplace=True)
                    bin_summary = bin_summary.append(sample_bin)
        return bin_summary

    def bin_result_summary_final(self, var_select_01=None):
        """
        规则效果分析和统计最终结果
        :return:              最终分箱结果汇总
        """
        var_select_01 = var_select_01 if var_select_01 is not None else self.describe_stat_ana()
        bin_summary_01 = self.bin_result_summary()
        bin_summary_select_var = ['序号', '分析时间', '样本类型', '坏客户定义', '变量英文名', '变量中文名',
                                  '样本区间', '%Bad_Rate(不含缺失值)', '%Bad_Rate(包含缺失值)', '标签1']
        bin_summary_02 = pd.merge(var_select_01[bin_summary_select_var], bin_summary_01,
                                  on=['变量英文名', '样本类型', '坏客户定义'], how='left')
        # 添加标签3，此处标签3的结果等于标签2的结果
        filter2 = bin_summary_02
        filter2['标签3'] = 'N'
        for sample_type in filter2.样本类型.unique():
            for target_ls in filter2.坏客户定义.unique():
                filter2_ls = filter2[(filter2.样本类型 == sample_type) & (filter2.坏客户定义 == target_ls)]
                for varname in filter2_ls[(filter2_ls.标签1 == 'Y') & (filter2_ls.标签2 == 'Y')]['变量中文名'].tolist():
                    data1 = filter2_ls[
                        (filter2_ls.标签1 == 'Y') & (filter2_ls.标签2 == 'Y') & (filter2_ls.变量中文名 == varname)]
                    if len(data1) >= 1:
                        var = data1.变量英文名[data1.Odds == data1.Odds.max()].values[0]
                        filter2['标签3'][
                            (filter2.标签1 == 'Y') & (filter2.标签2 == 'Y') & (filter2.变量英文名 == var) & (
                                    filter2.坏客户定义 == target_ls)] = 'Y'
        filter2 = filter2[['序号', '分析时间', '样本类型', '坏客户定义', '变量英文名', '变量中文名',
                           '样本区间', '%Bad_Rate(不含缺失值)', '%Bad_Rate(包含缺失值)', 'Threshold', 'type', '#Obs',
                           '%Obs',
                           '#Bad', '%Bin_Bad_Rate', 'Odds', 'Lift', '标签1', '标签2', '标签3']]
        return filter2

    def bin_result_detail(self, var_select_02=None):
        """
        分箱结果明细
        :return:        分箱结果明细
        """
        var_select_02 = var_select_02 if var_select_02 is not None else self.bin_result_summary_final()
        bin_summary_details = pd.DataFrame(
            columns=['序号', '分析时间', '样本类型', '坏客户定义', '变量英文名', '变量中文名', '样本区间', '标签1',
                     '标签2',
                     '标签3', 'Bin', '#Obs', '%Obs', '#Cum_Obs',
                     '%Cum_Obs', '#Good', '%Good', '#Cum_Good', '%Cum_Good', '#Bad', '%Bad', '#Cum_Bad',
                     '%Cum_Bad', '%Bad_Rate', 'WOE', 'IV(bin)', 'IV(total)', 'Odds1', 'Odds2', 'Lift'])
        for sample_type_sub in self.sample_type:
            print('正在分析的样本类型为：', sample_type_sub)
            if '其他' in sample_type_sub:
                describe_data = self.my_data[self.my_data[self.sample_type_col[sample_type_sub][0]].map(
                    lambda x: str(x) not in self.sample_type_col[sample_type_sub][1])]
            elif 'Total' in sample_type_sub:
                describe_data = self.my_data
            else:
                describe_data = self.my_data[self.my_data[self.sample_type_col[sample_type_sub][0]].map(
                    lambda x: str(x) in self.sample_type_col[sample_type_sub][1])]
            target = self.sample_type_target[sample_type_sub]
            for target_sub in target:
                mydata1 = describe_data[describe_data[self.target_ripe[target_sub][0]] == 1]  # 获取成熟样本
                mydata1 = mydata1.drop(labels=self.target_del_col[target_sub], axis=1)
                min_rate = self.target_min_rate[target_sub][0]
                print(sample_type_sub, target_sub, '每箱最小占比：', min_rate, '数据量：', len(mydata1))
                for var in mydata1.columns[:-1]:
                    print('正在分析变量:', var)
                    try:
                        sample_bin = self.get_bin_lift(data=mydata1, flag_name=target_sub, factor_name=var,
                                                       min_rate=min_rate)
                    except:
                        value = ['(-inf,inf)', len(mydata1), 1, len(mydata1), 1, len(mydata1[mydata1[target_sub] == 0]),
                                 1,
                                 len(mydata1[mydata1[target_sub] == 0]), 1,
                                 len(mydata1[mydata1[target_sub] == 1]), 1, len(mydata1[mydata1[target_sub] == 1]), 1,
                                 len(mydata1[mydata1[target_sub] == 1]) / len(mydata1),
                                 np.NaN, np.NaN, np.NaN, 1, 1, 1]
                        sample_bin = pd.DataFrame([value],
                                                  columns=['Bin', '#Obs', '%Obs', '#Cum_Obs', '%Cum_Obs', '#Good',
                                                           '%Good',
                                                           '#Cum_Good', '%Cum_Good', '#Bad', '%Bad', '#Cum_Bad',
                                                           '%Cum_Bad',
                                                           '%Bad_Rate', 'WOE', 'IV(bin)', 'IV(total)', 'Odds1', 'Odds2',
                                                           'Lift'])
                    if len(sample_bin) <= 1:
                        value = ['(-inf,inf)', len(mydata1), 1, len(mydata1), 1, len(mydata1[mydata1[target_sub] == 0]),
                                 1,
                                 len(mydata1[mydata1[target_sub] == 0]), 1,
                                 len(mydata1[mydata1[target_sub] == 1]), 1, len(mydata1[mydata1[target_sub] == 1]), 1,
                                 len(mydata1[mydata1[target_sub] == 1]) / len(mydata1), np.NaN, np.NaN, np.NaN, 1, 1, 1]
                        sample_bin = pd.DataFrame([value],
                                                  columns=['Bin', '#Obs', '%Obs', '#Cum_Obs', '%Cum_Obs', '#Good',
                                                           '%Good',
                                                           '#Cum_Good', '%Cum_Good', '#Bad', '%Bad', '#Cum_Bad',
                                                           '%Cum_Bad',
                                                           '%Bad_Rate', 'WOE', 'IV(bin)', 'IV(total)', 'Odds1', 'Odds2',
                                                           'Lift'])
                    sample_bin['变量英文名'] = var
                    sample_bin['样本类型'] = sample_type_sub
                    sample_bin['坏客户定义'] = target_sub
                    var_msg = var_select_02.loc[
                        (var_select_02.样本类型 == sample_type_sub) & (var_select_02.变量英文名 == var) & (
                                var_select_02.坏客户定义 == target_sub), ['序号', '分析时间', '样本类型', '坏客户定义',
                                                                          '变量英文名', '变量中文名',
                                                                          '样本区间', '标签1', '标签2', '标签3']]
                    merge = pd.merge(var_msg, sample_bin, on=['变量英文名', '样本类型', '坏客户定义'], how='left')
                    bin_summary_details = bin_summary_details.append(merge)
        return bin_summary_details

    def get_summary(self, var_select_02=None):
        """
        4. 变量分析步骤说明及分析结果统计
        :return: 泛化变量汇总信息
        """
        aa = var_select_02 if var_select_02 is not None else self.bin_result_summary_final()
        # 此方法要保证变量类型唯一 ，否则的话 summary_info=aa[['变量开发','信息大类','信息类型','变量类型']].drop_duplicates().reset_index()
        summary_info = aa[['样本类型', '坏客户定义']].drop_duplicates().reset_index(drop=True)

        var_num = []
        var_num_label1 = []
        var_num_label2 = []
        var_num_label3 = []
        for row in summary_info.iterrows():
            data = aa[(aa.样本类型 == row[1][0]) & (aa.坏客户定义 == row[1][1])]
            var_num.append(len(data))
            data1 = aa[(aa.样本类型 == row[1][0]) & (aa.坏客户定义 == row[1][1]) & (aa.标签1 == 'Y')]
            var_num_label1.append(len(data1))
            data2 = aa[
                (aa.样本类型 == row[1][0]) & (aa.坏客户定义 == row[1][1]) & (aa.标签1 == 'Y') & (aa.标签2 == 'Y')]
            var_num_label2.append(len(data2))
            data3 = aa[
                (aa.样本类型 == row[1][0]) & (aa.坏客户定义 == row[1][1]) & (aa.标签1 == 'Y') & (aa.标签2 == 'Y') & (
                        aa.标签3 == 'Y')]
            var_num_label3.append(len(data3))

        summary_info['变量总数'] = var_num
        summary_info['标签1筛选变量数'] = var_num_label1
        summary_info['标签1剔除变量数'] = summary_info['变量总数'] - summary_info['标签1筛选变量数']
        summary_info['标签2筛选变量数'] = var_num_label2
        summary_info['标签2剔除变量数'] = summary_info['标签1筛选变量数'] - summary_info['标签2筛选变量数']
        summary_info['标签3筛选变量数'] = var_num_label3
        summary_info['标签3剔除变量数'] = summary_info['标签2筛选变量数'] - summary_info['标签3筛选变量数']
        summary_info['剩余变量占比'] = summary_info['标签3筛选变量数'] / summary_info['变量总数']

        ###最终汇总结果输出
        summary_info = summary_info[['样本类型', '坏客户定义', '变量总数',
                                     '标签1剔除变量数', '标签1筛选变量数', '标签2剔除变量数', '标签2筛选变量数',
                                     '标签3剔除变量数', '标签3筛选变量数', '剩余变量占比']]
        summary_info = summary_info.reset_index(drop=True)
        sp = summary_info.sum().tolist()[2:-1]
        k1 = ['总计'] + [''] + sp + [sp[-1] / sp[0] if sp[0] > 0 else ['总计'] + sp + [0]]
        summary_info.loc[len(summary_info)] = k1
        return summary_info

    def get_rule_dict(self, var_select_02=None):
        var_select_02 = var_select_02 if var_select_02 is not None else self.bin_result_summary_final()

        # 筛选标签3为Y的规则进行泛化
        var_select_02 = var_select_02[var_select_02.标签3 == 'Y']
        df_rule_dict = var_select_02[
            ['序号', '分析时间', '样本类型', '样本区间', '坏客户定义', '变量英文名', '变量中文名',
             'type', 'Threshold', '%Bad_Rate(包含缺失值)', '#Obs', '%Obs', '#Bad',
             '%Bin_Bad_Rate', 'Odds', 'Lift']]

        df_rule_dict.rename(
            columns={'序号': 'Seq', '分析时间': 'Ana_Date', '样本类型': 'Sample_Type', '样本区间': 'Sample_Range',
                     '坏客户定义': 'Target', '变量英文名': 'Var', '变量中文名': 'Description', 'type': 'Direction',
                     '%Bad_Rate(包含缺失值)': '%Bad_Rate'}, inplace=True)

        var_chinese = []
        for i, j in zip(df_rule_dict.loc[:, 'Var'], df_rule_dict.loc[:, 'Description']):
            print(i, j)
            try:
                pipei = re.findall('[0-9]+.{1,3}', i)[-1:][0]
                suoyin = re.search(pipei, i).start()
                pipei = i[suoyin:]
                var_chinese.append(j.replace('XX时间', pipei))
            except:
                var_chinese.append(j)

        df_rule_dict['Description'] = var_chinese

        df_rule_dict['Rule_Name'] = ['single_var_' + i for i in df_rule_dict.loc[:, 'Seq']]
        df_rule_dict['Rule_Category'] = '单变量规则'
        # FR是欺诈类型规则，CR是信用类型规则
        df_rule_dict['Rule_Type'] = df_rule_dict['Target'].map(lambda x: 'FR' if x == 'fpd_30_act' else 'CR')

        df_rule_dict = df_rule_dict[['Ana_Date', 'Seq', 'Sample_Range', 'Rule_Name', 'Rule_Category', 'Rule_Type',
                                     'Sample_Type', 'Target', 'Var', 'Description', 'Direction', 'Threshold',
                                     '%Bad_Rate', '#Obs', '%Obs', '#Bad', '%Bin_Bad_Rate', 'Odds', 'Lift']]

        df_rule_dict['id'] = df_rule_dict.Seq.map(lambda x: int(x.replace(self.ana_people, '')))
        df_rule_dict.sort_values(by='id', inplace=True)
        del df_rule_dict['id']
        return df_rule_dict
