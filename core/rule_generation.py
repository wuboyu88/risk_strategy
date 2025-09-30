import copy
import pandas as pd
import datetime
from core.utils import get_cv, cv_type, calculate_var_lift, calculate_var_odds, add_serial_number
from core.excel_template_generation import rule_combine_results_to_excel, rule_combine_results_01_to_excel


class SingleVarRuleGeneration:
    """
    单维度策略泛化
    """

    def __init__(self, data, rules_dict, rule_all, use_credit_flag, circle_month, circle_week, circle_day,
                 subset_total, sample_type_col, path_rule, target_ripe=None, base_lift=None):
        """
        1.13 基于数据字典泛化结果汇总并输出
        :param data:            需要分析的数据
        :param rules_dict:      阈值测算输出的规则字典
        :param rule_all:        已有所有规则汇总后的字段名称
        :param use_credit_flag: 是否用信列
        :param circle_month:    申请月对应的列
        :param circle_week:     申请周对应的列
        :param circle_day:      申请日对应的列
        :param subset_total:    是否获取每个子集作为计算整体
        :param sample_type_col: 若测算样本是整个样本的子集，需配置sample_type_col参数，指名样本类型从哪个字段获取，与测算环节参数一样
        :param path_rule:       规则保存路径
        :param target_ripe      获取目标字段对应的是否成熟标签，与测算环节参数一样
        :param base_lift:       临界Lift
        """
        self.data = data
        self.rules_dict = rules_dict
        self.rule_all = rule_all
        self.use_credit_flag = use_credit_flag
        self.circle_month = circle_month
        self.circle_week = circle_week
        self.circle_day = circle_day
        self.subset_total = subset_total
        self.sample_type_col = sample_type_col
        self.path_rule = path_rule
        self.target_ripe = target_ripe
        self.base_lift = base_lift

    def get_month_odds(self, data, rule_name, rule_type, cut_point, target, sample_type, month, direction, var):
        """
        1.7按月对规则进行泛化，分析规则触碰情况和风险表现情况
        :param data:            数据框
        :param rule_name:       规则名
        :param rule_type:       规则类型
        :param cut_point:       切点，cut-off
        :param target:          目标字段
        :param sample_type:      泛化样本类型
        :param month:           要泛化的具体月
        :param direction:       变量取值方向
        :param var:             泛化变量名
        :return:                按月泛化分析结果
        """
        data = copy.deepcopy(data)
        data = data[data[self.circle_month] == month]
        dic = dict()
        dic['报告日期'] = datetime.datetime.now().strftime('%Y-%m-%d')
        if sample_type == 'Total':
            len_prod = len(data['product_name'].unique())
            if len_prod >= 3:
                dic['产品名称'] = str(data['product_name'].values[0]) + '等' + str(len_prod) + '个产品'
            elif len_prod >= 2:
                dic['产品名称'] = str(data['product_name'].unique()[0]) + '&' + str(data['product_name'].unique()[1])
            else:
                dic['产品名称'] = str(data['product_name'].unique()[0])
        elif sample_type == '其他':
            data_prod = \
                data[data[self.sample_type_col[sample_type][0]].map(
                    lambda x: str(x) not in self.sample_type_col[sample_type][1])][
                    'product_name'].unique()
            len_prod = len(data_prod)
            if len_prod >= 3:
                dic['产品名称'] = str(data_prod[0]) + '等' + str(len_prod) + '个产品'
            elif len_prod >= 2:
                dic['产品名称'] = str(data_prod[0]) + '&' + str(data_prod[1])
            else:
                dic['产品名称'] = str(data_prod[0])
        elif sample_type == self.sample_type_col[sample_type][1][0]:
            data_prod = \
                data[data[self.sample_type_col[sample_type][0]].map(
                    lambda x: str(x) in self.sample_type_col[sample_type][1])][
                    'product_name'].unique()
            len_prod = len(data_prod)
            if len_prod >= 3:
                dic['产品名称'] = str(data_prod[0]) + '等' + str(len_prod) + '个产品'
            elif len_prod >= 2:
                dic['产品名称'] = str(data_prod[0]) + '&' + str(data_prod[1])
            else:
                dic['产品名称'] = str(data_prod[0])
        dic['样本类型'] = sample_type
        dic['风险类型'] = '短期风险' if target == 'fpd_30_act' else '中长期风险'
        dic['目标字段'] = target
        dic['规则名称'] = rule_name
        dic['规则类型'] = rule_type
        dic['申请月'] = month
        dic['申请量'] = len(data)
        dic['通过量'] = len(data[data[self.rule_all] == 0])
        dic['通过率'] = dic['通过量'] / dic['申请量'] if dic['申请量'] > 0 else None
        dic['用信量'] = len(data[data[self.use_credit_flag] == 1])
        dic['用信率'] = dic['用信量'] / dic['通过量'] if dic['通过量'] > 0 else None
        dic['置前触碰量'] = len(data[data[self.rule_all] == 1])
        ## 统计逾期成熟样本量
        tmp15 = data[data['agr_fpd_15'] == 1]
        tmp = data[data[self.target_ripe[target][0]] == 1]
        tmp_no_hit = None
        tmp_sub = None
        tmp_no_hit15 = None
        tmp_sub15 = None
        if '>' in direction:
            if sample_type == 'Total':
                dic['策略触碰量'] = len(data[data[var] > cut_point])
                dic['重复触碰量'] = len(data[(data[self.rule_all] == 1) & (data[var] > cut_point)])
                dic['额外触碰量'] = len(data[(data[self.rule_all] == 0) & (data[var] > cut_point)])
                dic['置后触碰量'] = len(data[(data[self.rule_all] == 1) | (data[var] > cut_point)])
                dic['置前触碰率'] = dic['置前触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['策略触碰率'] = dic['策略触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['重复触碰率'] = dic['重复触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['额外触碰率'] = dic['额外触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['置后触碰率'] = dic['置后触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['重复触碰占策略触碰比例'] = dic['重复触碰量'] / dic['策略触碰量'] if dic['策略触碰量'] > 0 else None
                dic['额外触碰占策略触碰比例'] = dic['额外触碰量'] / dic['策略触碰量'] if dic['策略触碰量'] > 0 else None
                dic['整体成熟量'] = len(tmp)
                dic['额外触碰成熟量'] = len(
                    tmp[(tmp[self.rule_all] == 0) & (tmp[var] > cut_point)])
                dic['整体成熟坏样本量'] = len(tmp[tmp[target] == 1])
                dic['额外触碰成熟坏样本量'] = len(
                    tmp[(tmp[self.rule_all] == 0) & (tmp[target] == 1) & (tmp[var] > cut_point)])
                dic['fpd15整体成熟量'] = len(tmp15)
                dic['fpd15额外触碰成熟量'] = len(tmp15[(tmp15[self.rule_all] == 0) & (tmp15[var] > cut_point)])
                dic['fpd15整体成熟坏样本量'] = len(tmp15[tmp15['fpd_15_act'] == 1])
                dic['fpd15额外触碰成熟坏样本量'] = len(
                    tmp15[(tmp15[self.rule_all] == 0) & (tmp15[var] > cut_point) & (tmp15['fpd_15_act'] == 1)])
                dic['整体逾期率'] = len(tmp[tmp[target] == 1]) / dic['整体成熟量'] if dic['整体成熟量'] > 0 else None
                dic['额外触碰逾期率'] = dic['额外触碰成熟坏样本量'] / dic['额外触碰成熟量'] if dic[
                                                                                                   '额外触碰成熟量'] > 0 else None
                dic['置后触碰整体逾期率'] = (dic['整体成熟坏样本量'] - dic['额外触碰成熟坏样本量']) / (
                        dic['整体成熟量'] - dic['额外触碰成熟量']) if (dic['整体成熟量'] - dic[
                    '额外触碰成熟量']) > 0 else None
                dic['逾期率下降值'] = dic['整体逾期率'] - dic['置后触碰整体逾期率'] if dic[
                                                                                           '置后触碰整体逾期率'] is not None else None
                dic['逾期率下降幅度'] = (dic['整体逾期率'] - dic['置后触碰整体逾期率']) / dic['整体逾期率'] if (
                        dic['整体逾期率'] is not None and dic['置后触碰整体逾期率'] is not None and
                        dic['整体逾期率'] != 0) else None
                tmp_sub = tmp
                tmp_no_hit = tmp[(tmp[var] <= cut_point)]
                tmp_sub15 = tmp15
                tmp_no_hit15 = tmp15[tmp15[var] <= cut_point]
            elif sample_type == '其他':
                dic['策略触碰量'] = len(data[(data[var] > cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1]))])
                dic['重复触碰量'] = len(data[(data[self.rule_all] == 1) & (data[var] > cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1]))])
                dic['额外触碰量'] = len(data[(data[self.rule_all] == 0) & (data[var] > cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1]))])
                dic['置后触碰量'] = len(data[(data[self.rule_all] == 1) | ((data[var] > cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1])))])
                dic['置前触碰率'] = dic['置前触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['策略触碰率'] = dic['策略触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['重复触碰率'] = dic['重复触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['额外触碰率'] = dic['额外触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['置后触碰率'] = dic['置后触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['重复触碰占策略触碰比例'] = dic['重复触碰量'] / dic['策略触碰量'] if dic['策略触碰量'] > 0 else None
                dic['额外触碰占策略触碰比例'] = dic['额外触碰量'] / dic['策略触碰量'] if dic['策略触碰量'] > 0 else None
                dic['整体成熟量'] = len(tmp)
                dic['额外触碰成熟量'] = len(tmp[(tmp[self.rule_all] == 0) & (tmp[var] > cut_point) & (
                    tmp[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1]))])
                dic['整体成熟坏样本量'] = len(tmp[(tmp[target] == 1)])
                dic['额外触碰成熟坏样本量'] = len(
                    tmp[(tmp[self.rule_all] == 0) & (tmp[target] == 1) & (tmp[var] > cut_point) & (
                        data[self.sample_type_col[sample_type][0]].map(
                            lambda x: str(x) not in self.sample_type_col[sample_type][1]))])
                dic['fpd15整体成熟量'] = len(tmp15)
                dic['fpd15额外触碰成熟量'] = len(tmp15[(tmp15[self.rule_all] == 0) & (tmp15[var] > cut_point) & (
                    tmp15[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1]))])
                dic['fpd15整体成熟坏样本量'] = len(tmp15[tmp15['fpd_15_act'] == 1])
                dic['fpd15额外触碰成熟坏样本量'] = len(tmp15[(tmp15[self.rule_all] == 0) & (tmp15[var] > cut_point) &
                                                             (tmp15[self.sample_type_col[sample_type][0]].map(
                                                                 lambda x: str(x) not in
                                                                           self.sample_type_col[sample_type][
                                                                               1])) & (tmp15['fpd_15_act'] == 1)])
                dic['整体逾期率'] = len(tmp[tmp[target] == 1]) / dic['整体成熟量'] if dic['整体成熟量'] > 0 else None
                dic['额外触碰逾期率'] = dic['额外触碰成熟坏样本量'] / dic['额外触碰成熟量'] if dic[
                                                                                                   '额外触碰成熟量'] > 0 else None
                dic['置后触碰整体逾期率'] = (dic['整体成熟坏样本量'] - dic['额外触碰成熟坏样本量']) / (
                        dic['整体成熟量'] - dic['额外触碰成熟量']) if (dic['整体成熟量'] - dic[
                    '额外触碰成熟量']) > 0 else None
                dic['逾期率下降值'] = dic['整体逾期率'] - dic['置后触碰整体逾期率'] if dic[
                                                                                           '置后触碰整体逾期率'] is not None else None
                dic['逾期率下降幅度'] = (dic['整体逾期率'] - dic['置后触碰整体逾期率']) / dic['整体逾期率'] if (
                        dic['整体逾期率'] is not None and dic['置后触碰整体逾期率'] is not None and
                        dic['整体逾期率'] != 0) else None
                tmp_sub = tmp[
                    tmp[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1])]
                tmp_no_hit = tmp[(((tmp[var] <= cut_point) & (
                    tmp[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1]))) |
                                  (tmp[self.sample_type_col[sample_type][0]].map(
                                      lambda x: str(x) in self.sample_type_col[sample_type][1])))]
                tmp_sub15 = tmp15[
                    tmp15[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1])]
                tmp_no_hit15 = tmp15[(((tmp15[var] <= cut_point) & (
                    tmp15[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1]))) |
                                      (tmp15[self.sample_type_col[sample_type][0]].map(
                                          lambda x: str(x) in self.sample_type_col[sample_type][1])))]
            elif sample_type == self.sample_type_col[sample_type][1][0]:
                dic['策略触碰量'] = len(data[(data[var] > cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1]))])
                dic['重复触碰量'] = len(data[(data[self.rule_all] == 1) & (data[var] > cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1]))])
                dic['额外触碰量'] = len(data[(data[self.rule_all] == 0) & (data[var] > cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1]))])
                dic['置后触碰量'] = len(data[(data[self.rule_all] == 1) | ((data[var] > cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1])))])
                dic['置前触碰率'] = dic['置前触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['策略触碰率'] = dic['策略触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['重复触碰率'] = dic['重复触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['额外触碰率'] = dic['额外触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['置后触碰率'] = dic['置后触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['重复触碰占策略触碰比例'] = dic['重复触碰量'] / dic['策略触碰量'] if dic['策略触碰量'] > 0 else None
                dic['额外触碰占策略触碰比例'] = dic['额外触碰量'] / dic['策略触碰量'] if dic['策略触碰量'] > 0 else None
                dic['整体成熟量'] = len(tmp)
                dic['额外触碰成熟量'] = len(tmp[(tmp[var] > cut_point) & (
                    tmp[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1]))])
                dic['整体成熟坏样本量'] = len(tmp[(tmp[target] == 1)])
                dic['额外触碰成熟坏样本量'] = len(
                    tmp[(tmp[self.rule_all] == 0) & (tmp[target] == 1) & (tmp[var] > cut_point) & (
                        data[self.sample_type_col[sample_type][0]].map(
                            lambda x: str(x) in self.sample_type_col[sample_type][1]))])
                dic['fpd15整体成熟量'] = len(tmp15)
                dic['fpd15额外触碰成熟量'] = len(tmp15[(tmp15[self.rule_all] == 0) & (tmp15[var] > cut_point) & (
                    tmp15[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1]))])
                dic['fpd15整体成熟坏样本量'] = len(tmp15[tmp15['fpd_15_act'] == 1])
                dic['fpd15额外触碰成熟坏样本量'] = len(tmp15[(tmp15[self.rule_all] == 0) & (tmp15[var] > cut_point) &
                                                             (tmp15[self.sample_type_col[sample_type][0]].map(
                                                                 lambda x: str(x) in self.sample_type_col[sample_type][
                                                                     1])) & (
                                                                     tmp15['fpd_15_act'] == 1)])
                dic['整体逾期率'] = len(tmp[tmp[target] == 1]) / dic['整体成熟量'] if dic['整体成熟量'] > 0 else None
                dic['额外触碰逾期率'] = dic['额外触碰成熟坏样本量'] / dic['额外触碰成熟量'] if dic[
                                                                                                   '额外触碰成熟量'] > 0 else None
                dic['置后触碰整体逾期率'] = (dic['整体成熟坏样本量'] - dic['额外触碰成熟坏样本量']) / (
                        dic['整体成熟量'] - dic['额外触碰成熟量']) if (dic['整体成熟量'] - dic[
                    '额外触碰成熟量']) > 0 else None
                dic['逾期率下降值'] = dic['整体逾期率'] - dic['置后触碰整体逾期率'] if dic[
                                                                                           '置后触碰整体逾期率'] is not None else None
                dic['逾期率下降幅度'] = (dic['整体逾期率'] - dic['置后触碰整体逾期率']) / dic['整体逾期率'] if (
                        dic['整体逾期率'] is not None and dic['置后触碰整体逾期率'] is not None and
                        dic['整体逾期率'] != 0) else None
                tmp_sub = tmp[
                    tmp[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1])]
                tmp_no_hit = tmp[(((tmp[var] <= cut_point) & (
                    tmp[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1]))) | (
                                      tmp[self.sample_type_col[sample_type][0]].map(
                                          lambda x: str(x) not in self.sample_type_col[sample_type][1])))]
                tmp_sub15 = tmp15[
                    tmp15[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1])]
                tmp_no_hit15 = tmp15[(((tmp15[var] <= cut_point) & (
                    tmp15[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1]))) |
                                      (tmp15[self.sample_type_col[sample_type][0]].map(
                                          lambda x: str(x) not in self.sample_type_col[sample_type][1])))]
        else:
            if sample_type == 'Total':
                dic['策略触碰量'] = len(data[data[var] <= cut_point])
                dic['重复触碰量'] = len(data[(data[self.rule_all] == 1) & (data[var] <= cut_point)])
                dic['额外触碰量'] = len(data[(data[self.rule_all] == 0) & (data[var] <= cut_point)])
                dic['置后触碰量'] = len(data[(data[self.rule_all] == 1) | (data[var] <= cut_point)])
                dic['置前触碰率'] = dic['置前触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['策略触碰率'] = dic['策略触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['重复触碰率'] = dic['重复触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['额外触碰率'] = dic['额外触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['置后触碰率'] = dic['置后触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['重复触碰占策略触碰比例'] = dic['重复触碰量'] / dic['策略触碰量'] if dic['策略触碰量'] > 0 else None
                dic['额外触碰占策略触碰比例'] = dic['额外触碰量'] / dic['策略触碰量'] if dic['策略触碰量'] > 0 else None
                dic['整体成熟量'] = len(tmp)
                dic['额外触碰成熟量'] = len(tmp[tmp[var] <= cut_point])
                dic['整体成熟坏样本量'] = len(tmp[tmp[target] == 1])
                dic['额外触碰成熟坏样本量'] = len(
                    tmp[(tmp[self.rule_all] == 0) & (tmp[target] == 1) & (tmp[var] <= cut_point)])
                dic['fpd15整体成熟量'] = len(tmp15)
                dic['fpd15额外触碰成熟量'] = len(tmp15[(tmp15[self.rule_all] == 0) & (tmp15[var] <= cut_point)])
                dic['fpd15整体成熟坏样本量'] = len(tmp15[tmp15['fpd_15_act'] == 1])
                dic['fpd15额外触碰成熟坏样本量'] = len(
                    tmp15[(tmp15[self.rule_all] == 0) & (tmp15[var] <= cut_point) & (tmp15['fpd_15_act'] == 1)])
                dic['整体逾期率'] = len(tmp[tmp[target] == 1]) / dic['整体成熟量'] if dic['整体成熟量'] > 0 else None
                dic['额外触碰逾期率'] = dic['额外触碰成熟坏样本量'] / dic['额外触碰成熟量'] if dic[
                                                                                                   '额外触碰成熟量'] > 0 else None
                dic['置后触碰整体逾期率'] = (dic['整体成熟坏样本量'] - dic['额外触碰成熟坏样本量']) / (
                        dic['整体成熟量'] - dic['额外触碰成熟量']) if (dic['整体成熟量'] - dic[
                    '额外触碰成熟量']) > 0 else None
                dic['逾期率下降值'] = dic['整体逾期率'] - dic['置后触碰整体逾期率'] if dic[
                                                                                           '置后触碰整体逾期率'] is not None else None
                dic['逾期率下降幅度'] = (dic['整体逾期率'] - dic['置后触碰整体逾期率']) / dic['整体逾期率'] if (
                        dic['整体逾期率'] is not None and dic['置后触碰整体逾期率'] is not None and
                        dic['整体逾期率'] != 0) else None
                tmp_sub = tmp
                tmp_no_hit = tmp[(tmp[var] > cut_point)]
                tmp_sub15 = tmp15
                tmp_no_hit15 = tmp15[tmp15[var] > cut_point]
            elif sample_type == '其他':
                dic['策略触碰量'] = len(data[(data[var] <= cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1]))])
                dic['重复触碰量'] = len(data[(data[self.rule_all] == 1) & (data[var] <= cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1]))])
                dic['额外触碰量'] = len(data[(data[self.rule_all] == 0) & (data[var] <= cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1]))])
                dic['置后触碰量'] = len(data[(data[self.rule_all] == 1) | ((data[var] <= cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1])))])
                dic['置前触碰率'] = dic['置前触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['策略触碰率'] = dic['策略触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['重复触碰率'] = dic['重复触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['额外触碰率'] = dic['额外触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['置后触碰率'] = dic['置后触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['重复触碰占策略触碰比例'] = dic['重复触碰量'] / dic['策略触碰量'] if dic['策略触碰量'] > 0 else None
                dic['额外触碰占策略触碰比例'] = dic['额外触碰量'] / dic['策略触碰量'] if dic['策略触碰量'] > 0 else None
                dic['整体成熟量'] = len(tmp)
                dic['额外触碰成熟量'] = len(tmp[(tmp[var] <= cut_point) & (
                    tmp[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1]))])
                dic['整体成熟坏样本量'] = len(tmp[(tmp[target] == 1)])
                dic['额外触碰成熟坏样本量'] = len(tmp[(tmp[target] == 1) & (tmp[var] <= cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1]))])
                dic['fpd15整体成熟量'] = len(tmp15)
                dic['fpd15额外触碰成熟量'] = len(tmp15[(tmp15[self.rule_all] == 0) & (tmp15[var] <= cut_point) & (
                    tmp15[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1]))])
                dic['fpd15整体成熟坏样本量'] = len(tmp15[tmp15['fpd_15_act'] == 1])
                dic['fpd15额外触碰成熟坏样本量'] = len(tmp15[(tmp15[self.rule_all] == 0) & (tmp15[var] <= cut_point) &
                                                             (tmp15[self.sample_type_col[sample_type][0]].map(
                                                                 lambda x: str(x) not in
                                                                           self.sample_type_col[sample_type][
                                                                               1])) & (tmp15['fpd_15_act'] == 1)])
                dic['整体逾期率'] = len(tmp[tmp[target] == 1]) / dic['整体成熟量'] if dic['整体成熟量'] > 0 else None
                dic['额外触碰逾期率'] = dic['额外触碰成熟坏样本量'] / dic['额外触碰成熟量'] if dic[
                                                                                                   '额外触碰成熟量'] > 0 else None
                dic['置后触碰整体逾期率'] = (dic['整体成熟坏样本量'] - dic['额外触碰成熟坏样本量']) / (
                        dic['整体成熟量'] - dic['额外触碰成熟量']) if (dic['整体成熟量'] - dic[
                    '额外触碰成熟量']) > 0 else None
                dic['逾期率下降值'] = dic['整体逾期率'] - dic['置后触碰整体逾期率'] if dic[
                                                                                           '置后触碰整体逾期率'] is not None else None
                dic['逾期率下降幅度'] = (dic['整体逾期率'] - dic['置后触碰整体逾期率']) / dic['整体逾期率'] if (
                        dic['整体逾期率'] is not None and dic['置后触碰整体逾期率'] is not None and
                        dic['整体逾期率'] != 0) else None
                tmp_sub = tmp[
                    tmp[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1])]
                tmp_no_hit = tmp[(((tmp[var] > cut_point) & (
                    tmp[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1]))) |
                                  (tmp[self.sample_type_col[sample_type][0]].map(
                                      lambda x: str(x) in self.sample_type_col[sample_type][1])))]
                tmp_sub15 = tmp15[
                    tmp15[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1])]
                tmp_no_hit15 = tmp15[(((tmp15[var] > cut_point) & (
                    tmp15[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1]))) |
                                      (tmp15[self.sample_type_col[sample_type][0]].map(
                                          lambda x: str(x) in self.sample_type_col[sample_type][1])))]
            elif sample_type == self.sample_type_col[sample_type][1][0]:
                dic['策略触碰量'] = len(data[(data[var] <= cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1]))])
                dic['重复触碰量'] = len(data[(data[self.rule_all] == 1) & (data[var] <= cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1]))])
                dic['额外触碰量'] = len(data[(data[self.rule_all] == 0) & (data[var] <= cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1]))])
                dic['置后触碰量'] = len(data[(data[self.rule_all] == 1) | ((data[var] <= cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1])))])
                dic['置前触碰率'] = dic['置前触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['策略触碰率'] = dic['策略触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['重复触碰率'] = dic['重复触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['额外触碰率'] = dic['额外触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['置后触碰率'] = dic['置后触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
                dic['重复触碰占策略触碰比例'] = dic['重复触碰量'] / dic['策略触碰量'] if dic['策略触碰量'] > 0 else None
                dic['额外触碰占策略触碰比例'] = dic['额外触碰量'] / dic['策略触碰量'] if dic['策略触碰量'] > 0 else None
                dic['整体成熟量'] = len(tmp)
                dic['额外触碰成熟量'] = len(tmp[(tmp[var] <= cut_point) & (
                    tmp[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1]))])
                dic['整体成熟坏样本量'] = len(tmp[(tmp[target] == 1)])
                dic['额外触碰成熟坏样本量'] = len(tmp[(tmp[target] == 1) & (tmp[var] <= cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1]))])
                dic['fpd15整体成熟量'] = len(tmp15)
                dic['fpd15额外触碰成熟量'] = len(tmp15[(tmp15[self.rule_all] == 0) & (tmp15[var] <= cut_point) & (
                    tmp15[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1]))])
                dic['fpd15整体成熟坏样本量'] = len(tmp15[tmp15['fpd_15_act'] == 1])
                dic['fpd15额外触碰成熟坏样本量'] = len(tmp15[(tmp15[self.rule_all] == 0) & (tmp15[var] <= cut_point) &
                                                             (tmp15[self.sample_type_col[sample_type][0]].map(
                                                                 lambda x: str(x) in self.sample_type_col[sample_type][
                                                                     1])) & (
                                                                     tmp15['fpd_15_act'] == 1)])
                dic['整体逾期率'] = len(tmp[tmp[target] == 1]) / dic['整体成熟量'] if dic['整体成熟量'] > 0 else None
                dic['额外触碰逾期率'] = dic['额外触碰成熟坏样本量'] / dic['额外触碰成熟量'] if dic[
                                                                                                   '额外触碰成熟量'] > 0 else None
                dic['置后触碰整体逾期率'] = (dic['整体成熟坏样本量'] - dic['额外触碰成熟坏样本量']) / (
                        dic['整体成熟量'] - dic['额外触碰成熟量']) if (dic['整体成熟量'] - dic[
                    '额外触碰成熟量']) > 0 else None
                dic['逾期率下降值'] = dic['整体逾期率'] - dic['置后触碰整体逾期率'] if dic[
                                                                                           '置后触碰整体逾期率'] is not None else None
                dic['逾期率下降幅度'] = (dic['整体逾期率'] - dic['置后触碰整体逾期率']) / dic['整体逾期率'] if (
                        dic['整体逾期率'] is not None and dic['置后触碰整体逾期率'] is not None and
                        dic['整体逾期率'] != 0) else None
                tmp_sub = tmp[
                    tmp[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1])]
                tmp_no_hit = tmp[(((tmp[var] > cut_point) & (
                    tmp[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1]))) |
                                  (tmp[self.sample_type_col[sample_type][0]].map(
                                      lambda x: str(x) not in self.sample_type_col[sample_type][1])))]
                tmp_sub15 = tmp15[
                    tmp15[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1])]
                tmp_no_hit15 = tmp15[(((tmp15[var] > cut_point) & (
                    tmp15[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1]))) |
                                      (tmp15[self.sample_type_col[sample_type][0]].map(
                                          lambda x: str(x) not in self.sample_type_col[sample_type][1])))]
        dic['额外触碰Odds'] = calculate_var_odds(data=tmp_no_hit, data_sub=tmp_sub, hit_flag=var, flag_name=target,
                                                 cut_point=cut_point, direction=direction)
        dic['额外触碰Lift'] = calculate_var_lift(data=tmp, data_sub=tmp_sub, hit_flag=var, flag_name=target,
                                                 cut_point=cut_point, direction=direction)
        dic['额外触碰fpd15_Odds'] = calculate_var_odds(data=tmp_no_hit15, data_sub=tmp_sub15, hit_flag=var,
                                                       flag_name='fpd_15_act', cut_point=cut_point,
                                                       direction=direction)
        dic['额外触碰fpd15_Lift'] = calculate_var_lift(data=tmp15, data_sub=tmp_sub15, hit_flag=var,
                                                       flag_name='fpd_15_act', cut_point=cut_point,
                                                       direction=direction)
        df_ls = pd.DataFrame.from_dict(dic, orient='index').T
        return df_ls

    def get_circle_hit(self, data, rule_name, rule_type, cut_point, target, sample_type, circle_column, circle_type,
                       circle, direction, var):
        """
        1.9按日/周对规则进行泛化，分析规则触碰情况
        :param data:  数据框
        :param rule_name: 规则名
        :param rule_type: 规则类型
        :param cut_point: 切点，cut-off
        :param target: 目标字段
        :param sample_type: 泛化样本类型
        :param circle_column: 申请日/周对应的列
        :param circle_type: 日/周
        :param circle: 要泛化的具体日/周
        :param direction: 变量取值方向
        :param var: 泛化变量名
        :return:  按日/周泛化分析结果
        """
        data = copy.deepcopy(data)
        data = data[data[circle_column] == circle]
        dic = dict()
        dic['报告日期'] = datetime.datetime.now().strftime('%Y-%m-%d')
        if sample_type == 'Total':
            len_prod = len(data['product_name'].unique())
            if len_prod >= 3:
                dic['产品名称'] = str(data['product_name'].values[0]) + '等' + str(len_prod) + '个产品'
            elif len_prod >= 2:
                dic['产品名称'] = str(data['product_name'].unique()[0]) + '&' + str(data['product_name'].unique()[1])
            else:
                dic['产品名称'] = str(data['product_name'].unique()[0])
        elif sample_type == '其他':
            data_prod = \
                data[data[self.sample_type_col[sample_type][0]].map(
                    lambda x: str(x) not in self.sample_type_col[sample_type][1])][
                    'product_name'].unique()
            len_prod = len(data_prod)
            if len_prod >= 3:
                dic['产品名称'] = str(data_prod[0]) + '等' + str(len_prod) + '个产品'
            elif len_prod >= 2:
                dic['产品名称'] = str(data_prod[0]) + '&' + str(data_prod[1])
            else:
                dic['产品名称'] = str(data_prod[0])
        elif sample_type == self.sample_type_col[sample_type][1][0]:
            data_prod = data[
                data[self.sample_type_col[sample_type][0]].map(
                    lambda x: str(x) in self.sample_type_col[sample_type][1])][
                'product_name'].unique()
            len_prod = len(data_prod)
            if len_prod >= 3:
                dic['产品名称'] = str(data_prod[0]) + '等' + str(len_prod) + '个产品'
            elif len_prod >= 2:
                dic['产品名称'] = str(data_prod[0]) + '&' + str(data_prod[1])
            else:
                dic['产品名称'] = str(data_prod[0])
        dic['样本类型'] = sample_type
        dic['风险类型'] = '短期风险' if target == 'fpd_30_act' else '中长期风险'
        dic['目标字段'] = target
        dic['规则名称'] = rule_name
        dic['规则类型'] = rule_type
        dic[f'申请{circle_type}'] = circle
        dic['申请量'] = len(data)
        dic['通过量'] = len(data[data[self.rule_all] == 0])
        dic['通过率'] = dic['通过量'] / dic['申请量'] if dic['申请量'] > 0 else None
        dic['用信量'] = len(data[data[self.use_credit_flag] == 1])
        dic['用信率'] = dic['用信量'] / dic['通过量'] if dic['通过量'] > 0 else None
        dic['置前触碰量'] = len(data[data[self.rule_all] == 1])
        if '>' in direction:
            if sample_type == 'Total':
                dic['策略触碰量'] = len(data[data[var] > cut_point])
                dic['重复触碰量'] = len(data[(data[self.rule_all] == 1) & (data[var] > cut_point)])
                dic['额外触碰量'] = len(data[(data[self.rule_all] == 0) & (data[var] > cut_point)])
                dic['置后触碰量'] = len(data[(data[self.rule_all] == 1) | (data[var] > cut_point)])
            elif sample_type == '其他':
                dic['策略触碰量'] = len(data[(data[var] > cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1]))])
                dic['重复触碰量'] = len(data[(data[self.rule_all] == 1) & (data[var] > cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1]))])
                dic['额外触碰量'] = len(data[(data[self.rule_all] == 0) & (data[var] > cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1]))])
                dic['置后触碰量'] = len(data[(data[self.rule_all] == 1) | ((data[var] > cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1])))])
            elif sample_type == self.sample_type_col[sample_type][1][0]:
                dic['策略触碰量'] = len(data[(data[var] > cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1]))])
                dic['重复触碰量'] = len(data[(data[self.rule_all] == 1) & (data[var] > cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1]))])
                dic['额外触碰量'] = len(data[(data[self.rule_all] == 0) & (data[var] > cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1]))])
                dic['置后触碰量'] = len(data[(data[self.rule_all] == 1) | ((data[var] > cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1])))])
        else:
            if sample_type == 'Total':
                dic['策略触碰量'] = len(data[data[var] <= cut_point])
                dic['重复触碰量'] = len(data[(data[self.rule_all] == 1) & (data[var] <= cut_point)])
                dic['额外触碰量'] = len(data[(data[self.rule_all] == 0) & (data[var] <= cut_point)])
                dic['置后触碰量'] = len(data[(data[self.rule_all] == 1) | (data[var] <= cut_point)])
            elif sample_type == '其他':
                dic['策略触碰量'] = len(data[(data[var] <= cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1]))])
                dic['重复触碰量'] = len(data[(data[self.rule_all] == 1) & (data[var] <= cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1]))])
                dic['额外触碰量'] = len(data[(data[self.rule_all] == 0) & (data[var] <= cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1]))])
                dic['置后触碰量'] = len(data[(data[self.rule_all] == 1) | ((data[var] <= cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1])))])
            elif sample_type == self.sample_type_col[sample_type][1][0]:
                dic['策略触碰量'] = len(data[(data[var] <= cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1]))])
                dic['重复触碰量'] = len(data[(data[self.rule_all] == 1) & (data[var] <= cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1]))])
                dic['额外触碰量'] = len(data[(data[self.rule_all] == 0) & (data[var] <= cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1]))])
                dic['置后触碰量'] = len(data[(data[self.rule_all] == 1) | ((data[var] <= cut_point) & (
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) in self.sample_type_col[sample_type][1])))])
        dic['置前触碰率'] = dic['置前触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
        dic['策略触碰率'] = dic['策略触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
        dic['重复触碰率'] = dic['重复触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
        dic['额外触碰率'] = dic['额外触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
        dic['置后触碰率'] = dic['置后触碰量'] / dic['申请量'] if dic['申请量'] > 0 else None
        dic['重复触碰占策略触碰比例'] = dic['重复触碰量'] / dic['策略触碰量'] if dic['策略触碰量'] > 0 else None
        dic['额外触碰占策略触碰比例'] = dic['额外触碰量'] / dic['策略触碰量'] if dic['策略触碰量'] > 0 else None
        df_ls = pd.DataFrame.from_dict(dic, orient='index').T
        return df_ls

    def get_circle_result(self, data, rule_name, rule_type, var, cut_point, target, sample_type,
                          circle_column, circle_type, direction, base_lift=None, target_ripe=None):
        """
        1.10 按日/周/月泛化结果汇总
        :param data:          需要分析的数据
        :param rule_name:     规则名
        :param rule_type:     规则类型
        :param var:           泛化变量名
        :param cut_point:     切点，cut-off
        :param target:        目标字段
        :param sample_type:    泛化样本类型
        :param circle_column: 申请日/周/月对应的列
        :param circle_type:   日/周/月
        :param direction:     变量取值方向
        :param base_lift:     临界Lift
        :param target_ripe:   获取目标字段对应的是否成熟标签，与测算环节参数一样
        :return:              所有泛化日/周/月泛化结果汇总
        """
        if self.subset_total:  ##获取每个计算整体
            if sample_type == 'Total':
                data = data
            elif sample_type == '其他':
                data = data[
                    data[self.sample_type_col[sample_type][0]].map(
                        lambda x: str(x) not in self.sample_type_col[sample_type][1])]
            elif sample_type == self.sample_type_col[sample_type][1][0]:
                data = data[data[self.sample_type_col[sample_type][0]].map(
                    lambda x: str(x) in self.sample_type_col[sample_type][1])]
        td = datetime.datetime.now().strftime('%Y-%m-%d')
        max_date = data[circle_column].max()
        circles = sorted(set(data[circle_column]))
        if circle_type == '周' and td <= max_date:
            circles = circles[-11:-1]
            data = data[data[circle_column].map(lambda x: x in circles)]
        elif circle_type in ['日', '周']:
            circles = circles[-10:]
            data = data[data[circle_column].map(lambda x: x in circles)]
        else:
            pass
        df_circle = None
        for i, circle in enumerate(circles):
            if circle_type == '月':
                tmp = self.get_month_odds(data=data, rule_name=rule_name, rule_type=rule_type, cut_point=cut_point,
                                          target=target, sample_type=sample_type, direction=direction, month=circle,
                                          var=var)
                print(f'{circle}{circle_type}的Lift计算完成')
            else:
                tmp = self.get_circle_hit(data=data, rule_name=rule_name, rule_type=rule_type,
                                          cut_point=cut_point, target=target, sample_type=sample_type,
                                          direction=direction,
                                          circle_column=circle_column, circle_type=circle_type, circle=circle, var=var)
                print(f'{circle}{circle_type}触碰模拟分析计算完成')
            if i == 0:
                df_circle = tmp
            else:
                df_circle = pd.concat([df_circle, tmp])
        for metric in ['置前触碰率', '策略触碰率', '重复触碰率', '额外触碰率', '置后触碰率']:
            df_circle[f'{metric}离散度'] = cv_type(
                get_cv(df_circle[metric]) if df_circle[metric].sum() > 0 else 0)

        if circle_type == '月':
            df_circle['额外触碰Lift大于目标值的月份占比'] = len(
                df_circle[df_circle['额外触碰Lift'] > base_lift]) / sum(
                df_circle['额外触碰Lift'].notnull()) if sum(df_circle['额外触碰Lift'].notnull()) > 0 else None
            try:
                df_circle['评估结论'] = '建议上线' if (df_circle['额外触碰Lift大于目标值的月份占比'].values[
                                                           0] >= 0.8) \
                                                      & ((df_circle['额外触碰率离散度'].values[
                                                              0] == '非常稳定') | (
                                                                 df_circle['策略触碰率离散度'].values[
                                                                     0] == '相对稳定')) else '不建议上线'
            except:
                df_circle['评估结论'] = '不建议上线'
        return df_circle

    def rule_combine_results(self):
        """
        1.13 基于数据字典泛化结果汇总并输出
        :return:   泛化结果汇总输出
        """
        for var in self.rules_dict.Var.unique():
            rules_dict01 = self.rules_dict[self.rules_dict.Var == var]
            min_index = rules_dict01.index.min()
            df_monthly = None
            df_weekly = None
            df_daily = None
            for row in rules_dict01.loc[min_index:min_index].iterrows():
                print('正在泛化的规则为：' + row[1]['Rule_Name'] + '\n' + '规则适用范围为：' + str(
                    row[1]['Sample_Type']) + '\n' + '目标字段为：' + row[1]['Target'])
                print('泛化的变量名称为:', var)
                rule_name = row[1]['Rule_Name']
                sample_type1 = str(row[1]['Sample_Type'])
                rule_type = row[1]['Rule_Type']
                target = row[1]['Target']
                cut_point = row[1]['Threshold']
                var = var
                direction = row[1]['Direction']
                df_monthly = self.get_circle_result(data=self.data, rule_name=rule_name, rule_type=rule_type, var=var,
                                                    cut_point=cut_point, target=target, sample_type=sample_type1,
                                                    circle_column=self.circle_month, circle_type='月',
                                                    direction=direction, base_lift=self.base_lift,
                                                    target_ripe=self.target_ripe)
                df_weekly = self.get_circle_result(data=self.data, rule_name=rule_name, rule_type=rule_type, var=var,
                                                   cut_point=cut_point, target=target, sample_type=sample_type1,
                                                   circle_column=self.circle_week, circle_type='周',
                                                   direction=direction)
                df_daily = self.get_circle_result(data=self.data, rule_name=rule_name, rule_type=rule_type, var=var,
                                                  cut_point=cut_point, target=target, sample_type=sample_type1,
                                                  circle_column=self.circle_day, circle_type='日',
                                                  direction=direction)
            if len(rules_dict01) > 1:
                for row in rules_dict01.loc[(min_index + 1):].iterrows():
                    print('正在泛化的规则为：' + row[1]['Rule_Name'] + '\n' + '规则适用范围为：' + str(
                        row[1]['Sample_Type']) + '\n' + '目标字段为：' + row[1]['Target'])
                    print('泛化的变量名称为:', var)
                    rule_name = row[1]['Rule_Name']
                    sample_type1 = row[1]['Sample_Type']
                    rule_type = row[1]['Rule_Type']
                    target = row[1]['Target']
                    cut_point = row[1]['Threshold']
                    var = var
                    direction = row[1]['Direction']
                    df_monthly_01 = self.get_circle_result(data=self.data, rule_name=rule_name, rule_type=rule_type,
                                                           var=var, cut_point=cut_point, target=target,
                                                           sample_type=sample_type1, circle_column=self.circle_month,
                                                           circle_type='月', direction=direction,
                                                           base_lift=self.base_lift, target_ripe=self.target_ripe)
                    df_monthly = pd.concat([df_monthly, df_monthly_01])
                    df_weekly_01 = self.get_circle_result(data=self.data, rule_name=rule_name, rule_type=rule_type,
                                                          var=var, cut_point=cut_point, target=target,
                                                          sample_type=sample_type1, circle_column=self.circle_week,
                                                          circle_type='周', direction=direction)
                    df_weekly = pd.concat([df_weekly, df_weekly_01])
                    df_daily_01 = self.get_circle_result(data=self.data, rule_name=rule_name, rule_type=rule_type,
                                                         var=var, cut_point=cut_point, target=target,
                                                         sample_type=sample_type1, circle_column=self.circle_day,
                                                         circle_type='日', direction=direction)
                    df_daily = pd.concat([df_daily, df_daily_01])
            # 按月分析结果处理
            df_monthly = add_serial_number(df_monthly)

            # 按周分析结果处理
            df_weekly = add_serial_number(df_weekly)

            # 按日分析结果处理
            df_daily = add_serial_number(df_daily)

            # 结果输出
            rule_combine_results_to_excel(self.path_rule, var, rules_dict01, self.base_lift, df_monthly, df_weekly,
                                          df_daily)

    def rule_combine_results_01(self, data, var, cut_point, direction, rule_name, rule_name_chinese, rule_type,
                                sample_type,
                                target):
        """
        1.14 规则合并泛化结果汇总并输出
        :param data:              需要分析的数据
        :param var:               泛化变量名
        :param cut_point:         切点，cut-off
        :param direction:         变量取值方向
        :param rule_name:         泛化规则英文名
        :param rule_name_chinese: 泛化规则中文名
        :param rule_type:         泛化规则类型
        :param sample_type:        泛化样本类型
        :param target:            目标字段
        :return:                  泛化结果汇总输出
        """
        ana_date = datetime.datetime.now().strftime('%Y-%m-%d')
        rules_dict01 = pd.DataFrame(
            {'Ana_Date': [ana_date], 'Rule_Name': [rule_name], 'Description': [rule_name_chinese],
             'Rule_Type': [rule_type],
             'Sample_Type': [sample_type], 'Target': [target], 'Threshold': [cut_point], 'Direction': [direction],
             'var': [var]})

        print(f'正在泛化的规则为：{rule_name}\n规则适用范围为：{sample_type}\n目标字段为：{target}')
        df_monthly = self.get_circle_result(data=data, rule_name=rule_name, rule_type=rule_type, var=var,
                                            cut_point=cut_point, target=target, sample_type=sample_type,
                                            circle_column=self.circle_month, circle_type='月', direction=direction,
                                            base_lift=self.base_lift, target_ripe=self.target_ripe)
        df_weekly = self.get_circle_result(data=data, rule_name=rule_name, rule_type=rule_type, var=var,
                                           cut_point=cut_point, target=target, sample_type=sample_type,
                                           circle_column=self.circle_week, circle_type='周', direction=direction)
        df_daily = self.get_circle_result(data=data, rule_name=rule_name, rule_type=rule_type, var=var,
                                          cut_point=cut_point, target=target, sample_type=sample_type,
                                          circle_column=self.circle_day, circle_type='日', direction=direction)
        # 按月分析结果处理
        df_monthly = add_serial_number(df_monthly)

        # 按周分析结果处理
        df_weekly = add_serial_number(df_weekly)

        # 按日分析结果处理
        df_daily = add_serial_number(df_daily)

        # 结果输出
        rule_combine_results_01_to_excel(self.path_rule, rule_name, rules_dict01, self.base_lift, df_monthly, df_weekly,
                                         df_daily)


class MultiVarRuleGeneration(SingleVarRuleGeneration):
    def __init__(self, data, rules_dict, rule_all, use_credit_flag, circle_month, circle_week, circle_day,
                 subset_total, sample_type_col, path_rule, target_ripe, base_lift, direction='>', cut_point=0):
        # 调用父类的__init__方法，完成父类的初始化
        super().__init__(data, rules_dict, rule_all, use_credit_flag, circle_month, circle_week, circle_day,
                         subset_total, sample_type_col, path_rule, target_ripe, base_lift)
        self.direction = direction
        self.cut_point = cut_point

    def rule_combine_results(self):
        """
        1.13 基于数据字典泛化结果汇总并输出
        :return:   泛化结果汇总输出
        """
        for var in self.rules_dict.Rule_Name.unique():
            rules_dict01 = self.rules_dict[self.rules_dict.Rule_Name == var]
            min_index = rules_dict01.index.min()
            df_monthly = None
            df_weekly = None
            df_daily = None
            for row in rules_dict01.loc[min_index:min_index].iterrows():
                print('正在泛化的规则为：' + row[1]['Rule_Name'] + '\n' + '规则适用范围为：' + str(
                    row[1]['Sample_Type']) + '\n' + '目标字段为：' + row[1]['Target'])
                print('泛化的变量名称为:', var)
                rule_name = row[1]['Rule_Name']
                sample_type1 = str(row[1]['Sample_Type'])
                rule_type = row[1]['Rule_Type']
                target = row[1]['Target']
                cut_point = self.cut_point
                var = var
                direction = self.direction
                df_monthly = self.get_circle_result(data=self.data, rule_name=rule_name, rule_type=rule_type, var=var,
                                                    cut_point=cut_point, target=target, sample_type=sample_type1,
                                                    circle_column=self.circle_month, circle_type='月',
                                                    direction=direction, base_lift=self.base_lift,
                                                    target_ripe=self.target_ripe)
                df_weekly = self.get_circle_result(data=self.data, rule_name=rule_name, rule_type=rule_type, var=var,
                                                   cut_point=cut_point, target=target, sample_type=sample_type1,
                                                   circle_column=self.circle_week, circle_type='周',
                                                   direction=direction)
                df_daily = self.get_circle_result(data=self.data, rule_name=rule_name, rule_type=rule_type, var=var,
                                                  cut_point=cut_point, target=target, sample_type=sample_type1,
                                                  circle_column=self.circle_day, circle_type='日',
                                                  direction=direction)

            # 按月分析结果处理
            df_monthly = add_serial_number(df_monthly)

            # 按周分析结果处理
            df_weekly = add_serial_number(df_weekly)

            # 按日分析结果处理
            df_daily = add_serial_number(df_daily)

            # 结果输出
            rule_combine_results_to_excel(self.path_rule, var, rules_dict01, self.base_lift, df_monthly, df_weekly,
                                          df_daily)
