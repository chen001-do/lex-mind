#!/usr/bin/env python3
# scripts/generate_cases.py
"""
法律案例数据生成脚本。
内置 80 个种子场景，通过 LLM 变体生成扩展至约 500 条案例，存入 SQLite。
用法: uv run python scripts/generate_cases.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import time
from dashscope import Generation
from app.core.config import DASHSCOPE_API_KEY, LLM_MODEL
from app.tools.case_db import init_db, insert_cases, get_case_count

# ════════════════════════════════════════
# 80 个种子场景 (8 大类 × 10 个)
# ════════════════════════════════════════
SEED_SCENARIOS = [
    # ── 婚姻家庭 (10) ──
    {"case_type": "婚姻家庭", "keywords": "离婚,财产分割,共同财产,房产", "fact_summary": "夫妻结婚8年后离婚，婚后购买的房产登记在一方名下，另一方要求分割。", "legal_basis": "《民法典》第1062条、第1087条", "conclusion": "婚后购买的房产属于夫妻共同财产，离婚时应进行分割，考虑双方贡献度。", "difficulty": "common"},
    {"case_type": "婚姻家庭", "keywords": "离婚,子女抚养权,抚养费", "fact_summary": "夫妻离婚后对8岁儿子的抚养权归属产生争议，双方均要求抚养。", "legal_basis": "《民法典》第1084条、第1085条", "conclusion": "法院应综合考量子女意愿、父母抚养能力和条件，以最有利于子女成长为原则判决。", "difficulty": "common"},
    {"case_type": "婚姻家庭", "keywords": "彩礼,返还,婚约财产", "fact_summary": "男方婚前给付彩礼20万元，婚后三个月女方提出离婚，男方要求返还彩礼。", "legal_basis": "《民法典》第1042条，《最高人民法院关于审理涉彩礼纠纷案件适用法律若干问题的规定》", "conclusion": "已办理结婚登记但共同生活时间较短的，可酌情返还部分彩礼。", "difficulty": "common"},
    {"case_type": "婚姻家庭", "keywords": "家庭暴力,人身保护令,离婚", "fact_summary": "女方因长期遭受丈夫殴打，向法院申请人身安全保护令并起诉离婚。", "legal_basis": "《反家庭暴力法》第23条、第29条，《民法典》第1079条", "conclusion": "存在家庭暴力的应当准予离婚，受害方可同时主张损害赔偿。", "difficulty": "common"},
    {"case_type": "婚姻家庭", "keywords": "婚前财产,个人财产,房产,首付", "fact_summary": "一方婚前支付首付购房，婚后共同还贷，离婚时对房产增值部分产生争议。", "legal_basis": "《民法典》第1063条，《婚姻家庭编解释一》第78条", "conclusion": "婚前首付方获得房屋所有权，婚后共同还贷及对应增值部分应补偿对方。", "difficulty": "common"},
    {"case_type": "婚姻家庭", "keywords": "非婚生子女,抚养费,亲子关系", "fact_summary": "非婚生子女的母亲要求孩子生父支付抚养费，但生父否认亲子关系。", "legal_basis": "《民法典》第1071条、第1073条", "conclusion": "非婚生子女享有与婚生子女同等权利，亲子鉴定确认关系后生父须支付抚养费。", "difficulty": "common"},
    {"case_type": "婚姻家庭", "keywords": "离婚,隐匿财产,少分或不分", "fact_summary": "离婚时发现一方在婚姻存续期间隐匿了价值50万元的股票资产。", "legal_basis": "《民法典》第1092条", "conclusion": "隐匿夫妻共同财产的一方在分割时可以少分或不分，离婚后发现的可在三年内起诉再分割。", "difficulty": "common"},
    {"case_type": "婚姻家庭", "keywords": "赡养义务,子女,老年人权益", "fact_summary": "70岁老人因子女拒绝支付赡养费向法院起诉，子女以父母偏心为由抗辩。", "legal_basis": "《民法典》第1067条、第1074条，《老年人权益保障法》第19条", "conclusion": "成年子女对父母有法定赡养义务，不得以任何理由拒绝。赡养费根据实际需要和子女经济能力确定。", "difficulty": "common"},
    {"case_type": "婚姻家庭", "keywords": "夫妻共同债务,债权人,担保", "fact_summary": "丈夫在外借款100万元用于赌博，债权人起诉要求妻子共同偿还。", "legal_basis": "《民法典》第1064条", "conclusion": "用于赌博的债务不属于夫妻共同债务，妻子无需承担还款责任。", "difficulty": "common"},
    {"case_type": "婚姻家庭", "keywords": "离婚冷静期,协议离婚,撤回", "fact_summary": "夫妻申请协议离婚后，在30天冷静期内一方反悔，另一方要求继续办理。", "legal_basis": "《民法典》第1077条", "conclusion": "离婚冷静期内任何一方可以撤回离婚申请，另一方不得强制继续办理。", "difficulty": "common"},

    # ── 劳动纠纷 (10) ──
    {"case_type": "劳动纠纷", "keywords": "违法解除,劳动合同,赔偿金,2N", "fact_summary": "员工入职3年后，公司在无正当理由下单方面解除劳动合同，未支付任何补偿。", "legal_basis": "《劳动合同法》第47条、第48条、第87条", "conclusion": "用人单位违法解除劳动合同的，应按经济补偿金标准的二倍支付赔偿金。", "difficulty": "common"},
    {"case_type": "劳动纠纷", "keywords": "加班费,加班工资,劳动仲裁", "fact_summary": "员工工作2年间每月平均加班40小时，公司按正常工资标准支付加班费，员工要求按法定标准补发。", "legal_basis": "《劳动法》第44条、《劳动合同法》第31条", "conclusion": "工作日加班应支付不低于工资150%、休息日200%、法定节假日300%的加班工资。", "difficulty": "common"},
    {"case_type": "劳动纠纷", "keywords": "工伤认定,工伤保险,上下班途中", "fact_summary": "员工在上班途中发生交通事故受伤，公司拒绝申请工伤认定。", "legal_basis": "《工伤保险条例》第14条、第17条", "conclusion": "上下班途中受到非本人主要责任的交通事故伤害的，应当认定为工伤。", "difficulty": "common"},
    {"case_type": "劳动纠纷", "keywords": "竞业限制,补偿金,违约金", "fact_summary": "员工离职后公司要求履行竞业限制义务但未支付补偿金，员工入职竞争公司后被起诉。", "legal_basis": "《劳动合同法》第23条、第24条", "conclusion": "三个月未支付竞业限制经济补偿的，劳动者可以请求解除竞业限制约定。", "difficulty": "complex"},
    {"case_type": "劳动纠纷", "keywords": "试用期,解除合同,录用条件", "fact_summary": "员工试用期第5个月被公司以不符合录用条件为由辞退，但公司未明确告知录用条件。", "legal_basis": "《劳动合同法》第19条、第21条、第39条", "conclusion": "试用期最长为6个月，但以不符合录用条件为由解除的，用人单位须证明已告知录用条件且经考核不合格。", "difficulty": "complex"},
    {"case_type": "劳动纠纷", "keywords": "年终奖,离职,劳动报酬", "fact_summary": "员工11月离职后，公司以'年终奖仅发放在职员工'为由拒发当年按比例计算的年终奖。", "legal_basis": "《劳动合同法》第18条、第30条", "conclusion": "年终奖如属于劳动报酬的组成部分，即使离职也有权按工作月份比例主张。", "difficulty": "common"},
    {"case_type": "劳动纠纷", "keywords": "未签劳动合同,双倍工资,二倍工资", "fact_summary": "员工入职8个月公司一直未与其签订书面劳动合同，离职后要求支付双倍工资差额。", "legal_basis": "《劳动合同法》第10条、第82条", "conclusion": "用人单位超过一个月不满一年未签订劳动合同的，应支付双倍工资（最多11个月）。", "difficulty": "common"},
    {"case_type": "劳动纠纷", "keywords": "孕期,女职工,解除合同,歧视", "fact_summary": "女职工怀孕后被公司以'岗位调整需要'为由调岗降薪，随后以不胜任新岗位为由辞退。", "legal_basis": "《劳动合同法》第42条、《女职工劳动保护特别规定》第5条", "conclusion": "女职工在孕期、产期、哺乳期的，用人单位不得无故解除劳动合同，调岗降薪构成违法。", "difficulty": "common"},
    {"case_type": "劳动纠纷", "keywords": "劳务派遣,同工同酬,连带责任", "fact_summary": "劳务派遣员工发现与用工单位同岗位正式员工的工资差距达40%，要求补发差额。", "legal_basis": "《劳动合同法》第63条、第92条", "conclusion": "被派遣劳动者享有与用工单位同类岗位劳动者同工同酬的权利，派遣单位和用工单位承担连带责任。", "difficulty": "complex"},
    {"case_type": "劳动纠纷", "keywords": "离职证明,拒绝出具,再就业", "fact_summary": "员工离职后原公司拒绝出具离职证明，导致新公司无法办理入职手续。", "legal_basis": "《劳动合同法》第50条、第89条", "conclusion": "用人单位应当在解除或终止劳动合同时出具证明，拒不出具造成损害的应赔偿。", "difficulty": "common"},

    # ── 合同纠纷 (10) ──
    {"case_type": "合同纠纷", "keywords": "违约金,过高,司法酌减", "fact_summary": "买卖合同中约定违约金为合同总价款的50%，买方违约后认为违约金过高拒绝支付。", "legal_basis": "《民法典》第585条，《合同法解释二》第29条", "conclusion": "违约金超过造成损失的30%即可能被认定为过高，法院可酌情调减。", "difficulty": "common"},
    {"case_type": "合同纠纷", "keywords": "格式条款,无效,消费者权益", "fact_summary": "健身房会员合同中约定'概不退费'，消费者受伤后要求退费被拒。", "legal_basis": "《民法典》第496条、第497条", "conclusion": "排除消费者主要权利、免除经营者自身责任的格式条款无效。", "difficulty": "common"},
    {"case_type": "合同纠纷", "keywords": "借款合同,利息,高利贷,LPR", "fact_summary": "民间借款约定年利率24%，借款人以利息过高为由拒绝按约定支付。", "legal_basis": "《民法典》第680条，最高人民法院民间借贷司法解释", "conclusion": "民间借贷利率不得超过一年期LPR的四倍，超过部分法院不予支持。", "difficulty": "common"},
    {"case_type": "合同纠纷", "keywords": "租赁合同,承租人优先购买权", "fact_summary": "房东在未通知租客的情况下将房屋卖给第三方，租客主张优先购买权。", "legal_basis": "《民法典》第726条", "conclusion": "出租人出卖租赁房屋的应在合理期限内通知承租人，承租人享有优先购买权。", "difficulty": "common"},
    {"case_type": "合同纠纷", "keywords": "定金,定金罚则,双倍返还", "fact_summary": "买方向卖方支付定金5万元后，卖方单方面拒绝出售，买方要求双倍返还定金。", "legal_basis": "《民法典》第586条、第587条", "conclusion": "收受定金的一方不履行债务的，应当双倍返还定金。定金不得超过合同总价的20%。", "difficulty": "common"},
    {"case_type": "合同纠纷", "keywords": "情势变更,不可抗力,合同解除", "fact_summary": "因政府拆迁导致租赁合同无法继续履行，承租方要求退还剩余租金和押金被拒。", "legal_basis": "《民法典》第533条、第563条", "conclusion": "因不可归责于双方的原因导致合同目的无法实现的，可以解除合同并根据公平原则分担损失。", "difficulty": "common"},
    {"case_type": "合同纠纷", "keywords": "买卖合同,质量瑕疵,退货", "fact_summary": "购买的二手汽车被鉴定为事故车，买方要求退还购车款被卖方拒绝。", "legal_basis": "《民法典》第610条、第617条，《消费者权益保护法》第55条", "conclusion": "出卖人交付的标的物不符合质量要求的，买受人可以请求退货。存在欺诈的适用惩罚性赔偿。", "difficulty": "common"},
    {"case_type": "合同纠纷", "keywords": "加盟合同,特许经营,信息披露", "fact_summary": "加盟商经营后发现品牌方提供的收入预期严重不实，要求解除加盟合同并退还加盟费。", "legal_basis": "《商业特许经营管理条例》第12条、第23条", "conclusion": "特许人隐瞒重要信息或提供虚假信息的，被特许人可以解除合同并要求赔偿。", "difficulty": "complex"},
    {"case_type": "合同纠纷", "keywords": "口头合同,效力,举证", "fact_summary": "双方口头约定合作开发项目，一方投入资金后另一方否认协议存在。", "legal_basis": "《民法典》第469条、第490条", "conclusion": "口头合同具有法律效力，但举证困难。当事人可通过转账记录、录音、证人等证据证明合同存在。", "difficulty": "common"},
    {"case_type": "合同纠纷", "keywords": "电子合同,电子签名,合同效力", "fact_summary": "通过电子签约平台签订的合同，一方事后以'电子签名未经认证'为由否认合同效力。", "legal_basis": "《电子签名法》第14条、《民法典》第491条", "conclusion": "可靠的电子签名与手写签名具有同等法律效力，合同依法成立并生效。", "difficulty": "common"},

    # ── 侵权纠纷 (10) ──
    {"case_type": "侵权", "keywords": "交通事故,人身损害赔偿,误工费", "fact_summary": "交通事故受害方因住院治疗3个月，要求肇事方赔偿医疗费、误工费、护理费等。", "legal_basis": "《民法典》第1179条、《道路交通安全法》第76条", "conclusion": "侵权人应赔偿医疗费、护理费、交通费、误工费、残疾赔偿金等损失。先由交强险赔付，不足部分按责任比例分担。", "difficulty": "common"},
    {"case_type": "侵权", "keywords": "医疗损害,医疗事故,举证责任", "fact_summary": "患者手术后出现并发症，认为是医院操作不当导致，医院以'已告知风险'为由拒绝赔偿。", "legal_basis": "《民法典》第1218条、第1222条", "conclusion": "医疗机构有过错的才承担责任。存在隐匿病历、违反诊疗规范等情形的推定有过错。", "difficulty": "complex"},
    {"case_type": "侵权", "keywords": "名誉权,网络侵权,诽谤", "fact_summary": "某人在社交媒体发布针对个人的不实言论，导致其社会评价降低。", "legal_basis": "《民法典》第1024条、第1025条、第1194条", "conclusion": "发布不实信息侵害他人名誉权的，应承担停止侵害、消除影响、赔礼道歉、赔偿损失等责任。", "difficulty": "common"},
    {"case_type": "侵权", "keywords": "高空抛物,不明侵权人,补偿责任", "fact_summary": "居民被楼上抛下的物品砸伤，但无法确定具体是哪一户所为。", "legal_basis": "《民法典》第1254条", "conclusion": "难以确定具体侵权人的，除能证明自己不是侵权人的外，由可能加害的建筑物使用人给予补偿。", "difficulty": "common"},
    {"case_type": "侵权", "keywords": "产品责任,缺陷产品,惩罚性赔偿", "fact_summary": "消费者购买的电动车电池发生爆炸导致烧伤，要求生产商赔偿。", "legal_basis": "《民法典》第1202条、第1207条，《消费者权益保护法》第55条", "conclusion": "因产品缺陷造成他人损害的，生产者应当承担侵权责任。明知缺陷仍生产的，可适用惩罚性赔偿。", "difficulty": "common"},
    {"case_type": "侵权", "keywords": "宠物伤人,动物侵权,管理人责任", "fact_summary": "遛狗时未拴绳的狗咬伤路人，狗主人以'是被咬人主动逗狗'为由拒绝全额赔偿。", "legal_basis": "《民法典》第1245条、第1246条", "conclusion": "饲养的动物造成他人损害的，动物饲养人应承担侵权责任。违反管理规定未对动物采取安全措施的，不因受害人故意而免责。", "difficulty": "common"},
    {"case_type": "侵权", "keywords": "环境污染,损害赔偿,举证责任倒置", "fact_summary": "附近工厂排放废气导致周边居民呼吸系统疾病增多，居民集体起诉要求赔偿。", "legal_basis": "《民法典》第1229条、第1230条，《环境保护法》第64条", "conclusion": "环境污染责任适用举证责任倒置，污染者需证明其行为与损害之间不存在因果关系。", "difficulty": "complex"},
    {"case_type": "侵权", "keywords": "网络平台,用户侵权,避风港原则", "fact_summary": "用户在短视频平台上传侵犯他人肖像权的视频，权利人要求平台承担连带责任。", "legal_basis": "《民法典》第1195条、第1197条", "conclusion": "平台接到侵权通知后及时采取删除等措施的，不承担责任；知道或应当知道侵权而未采取措施的承担连带责任。", "difficulty": "complex"},
    {"case_type": "侵权", "keywords": "精神损害赔偿,人格权,严重精神损害", "fact_summary": "受害人在交通事故中致残，要求肇事方赔偿精神损害抚慰金。", "legal_basis": "《民法典》第1183条", "conclusion": "侵害自然人人身权益造成严重精神损害的，被侵权人有权请求精神损害赔偿。", "difficulty": "common"},
    {"case_type": "侵权", "keywords": "共同侵权,连带责任,教唆", "fact_summary": "三人共同商议并实施了对某商铺的打砸行为，但其中一人仅负责望风未进入商铺。", "legal_basis": "《民法典》第1168条、第1169条", "conclusion": "二人以上共同实施侵权行为的，应当承担连带责任。教唆、帮助他人实施侵权行为的，承担连带责任。", "difficulty": "common"},

    # ── 刑事 (10) ──
    {"case_type": "刑事", "keywords": "盗窃罪,数额较大,量刑", "fact_summary": "被告人多次盗窃便利店商品，累计金额约5000元，被公诉机关起诉。", "legal_basis": "《刑法》第264条", "conclusion": "盗窃公私财物数额较大的，处三年以下有期徒刑、拘役或者管制，并处或者单处罚金。", "difficulty": "common"},
    {"case_type": "刑事", "keywords": "故意伤害,轻伤,刑事和解", "fact_summary": "两人因口角发生肢体冲突，一方被打致轻伤二级，受害方报警后双方愿意和解。", "legal_basis": "《刑法》第234条、《刑事诉讼法》第288条", "conclusion": "故意伤害致人轻伤的，可处三年以下有期徒刑。当事人达成和解且被告人真诚悔罪的，可以从宽处理。", "difficulty": "common"},
    {"case_type": "刑事", "keywords": "交通肇事,逃逸,自首", "fact_summary": "驾驶员发生交通事故致人死亡后逃离现场，次日主动到公安机关投案。", "legal_basis": "《刑法》第133条、第67条", "conclusion": "交通肇事后逃逸的处三年以上七年以下有期徒刑。主动投案如实供述的构成自首，可从轻或减轻处罚。", "difficulty": "common"},
    {"case_type": "刑事", "keywords": "诈骗罪,电信诈骗,数额巨大", "fact_summary": "被告人通过电话冒充公检法人员，骗取受害人转账共计80万元。", "legal_basis": "《刑法》第266条", "conclusion": "诈骗公私财物数额巨大的，处三年以上十年以下有期徒刑并处罚金。电信诈骗属于从重处罚情节。", "difficulty": "common"},
    {"case_type": "刑事", "keywords": "正当防卫,防卫过当,故意伤害", "fact_summary": "被告人在被三人围殴过程中掏出匕首反击致一人死亡，辩称属于正当防卫。", "legal_basis": "《刑法》第20条", "conclusion": "对正在进行的严重危及人身安全的暴力犯罪采取防卫行为造成不法侵害人伤亡的，不负刑事责任。", "difficulty": "complex"},
    {"case_type": "刑事", "keywords": "贪污罪,国家工作人员,认罪认罚", "fact_summary": "某国有企业财务人员利用职务便利侵吞公款120万元，案发后主动退赃并认罪认罚。", "legal_basis": "《刑法》第382条、第383条", "conclusion": "贪污数额巨大的处三年以上十年以下有期徒刑。认罪认罚且积极退赃的依法从宽处罚。", "difficulty": "complex"},
    {"case_type": "刑事", "keywords": "危险驾驶,醉驾,酒精含量", "fact_summary": "驾驶员被查获时血液酒精含量为180mg/100ml，但未发生交通事故。", "legal_basis": "《刑法》第133条之一", "conclusion": "醉酒驾驶机动车（血液酒精含量≥80mg/100ml）的，处拘役并处罚金。", "difficulty": "common"},
    {"case_type": "刑事", "keywords": "侵犯公民个人信息,出售信息,情节严重", "fact_summary": "房产中介员工将5000余条客户个人信息出售给装修公司获利3万元。", "legal_basis": "《刑法》第253条之一", "conclusion": "向他人出售或提供公民个人信息情节严重的，处三年以下有期徒刑或拘役，并处罚金。", "difficulty": "common"},
    {"case_type": "刑事", "keywords": "贪污贿赂,非国家工作人员受贿", "fact_summary": "某民营企业采购经理收受供应商回扣共计15万元，在采购中为其提供便利。", "legal_basis": "《刑法》第163条", "conclusion": "公司企业人员利用职务便利收受回扣归个人所有的，以非国家工作人员受贿罪论处。", "difficulty": "common"},
    {"case_type": "刑事", "keywords": "非法吸收公众存款,P2P,集资", "fact_summary": "某P2P平台未经批准通过网络向社会公众吸收资金共计5亿元，涉及投资人3000余人。", "legal_basis": "《刑法》第176条", "conclusion": "非法吸收公众存款扰乱金融秩序的处三年以上十年以下有期徒刑并处罚金。积极退赃退赔的可从宽。", "difficulty": "complex"},

    # ── 房产 (10) ──
    {"case_type": "房产", "keywords": "房屋买卖,一房二卖,违约责任", "fact_summary": "卖房人与买房人签订合同后又将房屋卖给第三人并办理了过户，第一个买房人起诉维权。", "legal_basis": "《民法典》第577条、第584条", "conclusion": "一房二卖构成根本违约，卖房人应承担违约责任，赔偿买房人实际损失包括房屋差价。", "difficulty": "common"},
    {"case_type": "房产", "keywords": "租赁纠纷,拖欠租金,解除合同", "fact_summary": "租客连续三个月未支付租金，房东要求解除租赁合同并收回房屋。", "legal_basis": "《民法典》第722条", "conclusion": "承租人无正当理由未支付或迟延支付租金的，出租人经催告后可解除合同。", "difficulty": "common"},
    {"case_type": "房产", "keywords": "拆迁补偿,征收,补偿标准", "fact_summary": "被征收人对政府公布的房屋征收补偿标准不满，认为远低于市场价。", "legal_basis": "《国有土地上房屋征收与补偿条例》第17条、第19条", "conclusion": "房屋征收补偿不得低于征收决定公告之日类似房地产的市场价格。被征收人有权申请行政复议或提起诉讼。", "difficulty": "common"},
    {"case_type": "房产", "keywords": "物业纠纷,物业费,服务质量", "fact_summary": "业主以物业公司安保不力导致家中被盗为由，拒缴物业费两年。", "legal_basis": "《民法典》第942条、第944条", "conclusion": "物业服务人应按约定提供服务，业主不得以未接受或无需接受服务为由拒交物业费。服务质量问题应另案主张。", "difficulty": "common"},
    {"case_type": "房产", "keywords": "产权纠纷,借名买房,实际权利人", "fact_summary": "因限购政策，甲借用乙的名义购买房屋，后乙拒绝配合将房屋过户给甲。", "legal_basis": "《民法典》第209条、第220条", "conclusion": "借名买房协议如不违反法律强制性规定一般有效，实际出资人有权要求出名人配合办理过户。", "difficulty": "complex"},
    {"case_type": "房产", "keywords": "二手房买卖,面积误差,差价退还", "fact_summary": "购买的二手房实际测绘面积比合同约定面积少了5平方米，买方要求退还差价。", "legal_basis": "《民法典》第610条、第617条", "conclusion": "交付房屋面积与约定不符的，面积误差比超出3%的买受人可以请求解除合同或退还差价。", "difficulty": "common"},
    {"case_type": "房产", "keywords": "相邻关系,采光权,通风", "fact_summary": "邻居新建的房屋严重遮挡了自家客厅的采光和通风，要求拆除部分建筑被拒。", "legal_basis": "《民法典》第293条、第294条", "conclusion": "建造建筑物不得妨碍相邻建筑物的通风、采光和日照。受妨碍的权利人可以请求排除妨碍或赔偿损失。", "difficulty": "common"},
    {"case_type": "房产", "keywords": "小产权房,买卖合同,合同效力", "fact_summary": "购买农村集体土地上的小产权房后，被相关部门认定为违法建筑予以拆除。买房人起诉要求退钱。", "legal_basis": "《民法典》第153条、《土地管理法》第63条", "conclusion": "小产权房买卖违反法律强制性规定，合同无效。双方按过错程度承担相应责任，卖方应退还购房款。", "difficulty": "complex"},
    {"case_type": "房产", "keywords": "装修纠纷,工期延误,质量不合格", "fact_summary": "装修公司延期三个月仍未完工，且已完成的墙面施工存在严重质量问题。", "legal_basis": "《民法典》第577条、第781条", "conclusion": "承揽人交付的工作成果不符合质量要求的，定作人可以请求修理、重作、减少报酬或赔偿损失。", "difficulty": "common"},
    {"case_type": "房产", "keywords": "土地使用权,70年,续期", "fact_summary": "住宅建设用地使用权即将满70年，业主咨询是否可以自动续期以及是否需要缴费。", "legal_basis": "《民法典》第359条", "conclusion": "住宅建设用地使用权期限届满的自动续期。续期费用的缴纳或减免依照法律法规办理。", "difficulty": "common"},

    # ── 公司 (10) ──
    {"case_type": "公司", "keywords": "股权转让,优先购买权,股东", "fact_summary": "有限责任公司股东将其股权转让给第三人，另一股东主张优先购买权并起诉。", "legal_basis": "《公司法》(2023修订) 第84条、第85条", "conclusion": "股东向股东以外的人转让股权的，应当书面通知其他股东，其他股东在同等条件下享有优先购买权。", "difficulty": "common"},
    {"case_type": "公司", "keywords": "公司决议,撤销之诉,程序违法", "fact_summary": "公司未通知某股东参会即形成股东会决议，该股东知情后起诉要求撤销决议。", "legal_basis": "《公司法》(2023修订) 第26条", "conclusion": "股东会召集程序违反法律或章程的，股东可自决议作出之日起六十日内请求法院撤销。", "difficulty": "common"},
    {"case_type": "公司", "keywords": "股东知情权,会计账簿,查阅权", "fact_summary": "小股东怀疑公司账目存在问题，要求查阅公司会计账簿和原始凭证被拒。", "legal_basis": "《公司法》(2023修订) 第57条", "conclusion": "股东有权查阅公司会计账簿，提出书面请求并说明目的。公司拒绝的，股东可向法院起诉。", "difficulty": "common"},
    {"case_type": "公司", "keywords": "公司解散,清算,清算义务", "fact_summary": "公司被吊销营业执照后股东未在法定期限内组织清算，债权人起诉要求股东对公司债务承担连带责任。", "legal_basis": "《公司法》(2023修订) 第232条", "conclusion": "公司被吊销营业执照后应在15日内组织清算组。逾期不清算的，清算义务人应对公司债务承担赔偿责任。", "difficulty": "complex"},
    {"case_type": "公司", "keywords": "法定代表人,越权行为,善意相对人", "fact_summary": "法定代表人未经股东会同意擅自以公司名义签订大额担保合同，公司以越权为由拒绝履行。", "legal_basis": "《民法典》第61条、《公司法》(2023修订) 第15条", "conclusion": "法定代表人超越权限订立的合同，除相对人知道或应当知道其越权外，对公司发生效力。", "difficulty": "complex"},
    {"case_type": "公司", "keywords": "股权代持,实际出资人,显名化", "fact_summary": "实际出资人要求变更为公司显名股东，但其他股东过半数不同意。", "legal_basis": "《公司法》(2023修订) 第56条", "conclusion": "实际出资人要求显名需经其他股东过半数同意，否则只能依据代持协议向名义股东主张权利。", "difficulty": "complex"},
    {"case_type": "公司", "keywords": "抽逃出资,注册资本,连带责任", "fact_summary": "公司股东在增资后将增资款项以'借款'名义转出，公司债权人要求该股东在抽逃范围内承担责任。", "legal_basis": "《公司法》(2023修订) 第53条", "conclusion": "股东抽逃出资的，在抽逃出资本息范围内对公司债务不能清偿的部分承担补充赔偿责任。", "difficulty": "complex"},
    {"case_type": "公司", "keywords": "公司人格否认,混同,连带责任", "fact_summary": "一人公司股东的个人账户与公司账户混用，公司无力偿债时债权人要求股东承担连带责任。", "legal_basis": "《公司法》(2023修订) 第23条", "conclusion": "一人公司股东不能证明公司财产独立于个人财产的，应对公司债务承担连带责任。", "difficulty": "common"},
    {"case_type": "公司", "keywords": "股权激励,退出机制,回购", "fact_summary": "员工通过股权激励获得公司股份，离职后公司拒绝按约定价格回购其持有的股权。", "legal_basis": "《公司法》(2023修订) 第162条", "conclusion": "股权激励属于合同关系，员工有权依据股权激励协议要求公司或其指定的第三方按约定价格回购股权。", "difficulty": "common"},
    {"case_type": "公司", "keywords": "对赌协议,业绩补偿,股份回购", "fact_summary": "投资人与目标公司签订对赌协议，目标公司未达到业绩承诺，投资人要求公司实际控制人履行回购义务。", "legal_basis": "《民法典》第577条、《公司法》(2023修订) 相关规定", "conclusion": "投资人与股东/实际控制人对赌的协议有效。与公司对赌的需履行减资程序，否则可能无法执行。", "difficulty": "complex"},

    # ── 知识产权 (10) ──
    {"case_type": "知识产权", "keywords": "商标侵权,近似商标,混淆", "fact_summary": "某公司在同类商品上使用与知名注册商标近似的标识，导致消费者混淆。", "legal_basis": "《商标法》第57条、第63条", "conclusion": "未经许可在相同商品上使用近似商标容易导致混淆的构成商标侵权，应停止侵权并赔偿损失。", "difficulty": "common"},
    {"case_type": "知识产权", "keywords": "著作权,抄袭,实质性相似", "fact_summary": "网络小说作者发现另一部作品的故事情节、人物关系与自己的高度相似，起诉抄袭。", "legal_basis": "《著作权法》第52条、第54条", "conclusion": "未经许可使用他人具有独创性的表达构成抄袭侵权。思想不属于保护对象，但具体表达受保护。", "difficulty": "complex"},
    {"case_type": "知识产权", "keywords": "专利侵权,实用新型,等同原则", "fact_summary": "某公司生产的产品与他人的实用新型专利在技术特征上存在细微差异，被专利权人起诉侵权。", "legal_basis": "《专利法》第64条、第71条", "conclusion": "被诉侵权技术方案包含与专利权利要求记载的全部技术特征相同或等同的特征的，构成侵权。", "difficulty": "complex"},
    {"case_type": "知识产权", "keywords": "商业秘密,竞业限制,不正当竞争", "fact_summary": "离职员工将原公司的客户名单和技术参数带到竞争对手公司使用，原公司以侵犯商业秘密起诉。", "legal_basis": "《反不正当竞争法》第9条、第17条", "conclusion": "非法获取、披露或使用他人商业秘密的构成不正当竞争，应停止侵权并赔偿损失。", "difficulty": "common"},
    {"case_type": "知识产权", "keywords": "字体侵权,商用授权,著作权", "fact_summary": "某电商商家使用未经授权的字体制作商品宣传图，被字体公司索赔10万元。", "legal_basis": "《著作权法》第3条、第54条", "conclusion": "具有独创性的字体属于美术作品受著作权保护，商业使用需要获得授权。", "difficulty": "common"},
    {"case_type": "知识产权", "keywords": "软件著作权,开源协议,GPL", "fact_summary": "某公司使用了GPL开源代码开发商业软件但未公开源代码，被开源社区投诉。", "legal_basis": "《著作权法》第3条、第53条，GPL许可协议", "conclusion": "使用GPL代码应遵守许可协议要求。对GPL代码的衍生作品也应开源，否则构成著作权侵权。", "difficulty": "complex"},
    {"case_type": "知识产权", "keywords": "商标恶意注册,囤积商标,无效", "fact_summary": "某公司大量注册与知名品牌近似的商标但均未实际使用，被权利人申请宣告无效。", "legal_basis": "《商标法》第4条、第44条", "conclusion": "不以使用为目的的恶意商标注册申请应当予以驳回或宣告无效。", "difficulty": "common"},
    {"case_type": "知识产权", "keywords": "地理标志,证明商标,产地", "fact_summary": "非产地生产者在其产品上使用与地理标志近似的名称，被地理标志权利人起诉。", "legal_basis": "《商标法》第16条、《地理标志产品保护规定》", "conclusion": "非产地产品使用地理标志或近似名称误导公众的构成侵权，应停止使用并赔偿损失。", "difficulty": "common"},
    {"case_type": "知识产权", "keywords": "网络转载,信息网络传播权,合理使用", "fact_summary": "某资讯网站未经授权转载了报社的新闻报道全文，被诉侵犯信息网络传播权。", "legal_basis": "《著作权法》第10条、第24条、《信息网络传播权保护条例》第6条", "conclusion": "转载时事新闻中的事实部分属于合理使用。但转载含独创性表达的作品全文须经许可并支付报酬。", "difficulty": "common"},
    {"case_type": "知识产权", "keywords": "AI生成内容,著作权归属,作者", "fact_summary": "某公司使用AI工具生成的图片被竞争对手未经许可使用，公司起诉侵权但被质疑著作权资格。", "legal_basis": "《著作权法》第3条、第11条", "conclusion": "AI生成内容的著作权归属尚无明确法律规定。若AI仅作为辅助工具且人类有创造性贡献的，可能受著作权保护。", "difficulty": "complex"},
]

# 变体生成 Prompt
VARIANT_PROMPT = """你是一位法律案例数据增强专家。请根据以下种子案例，生成{variant_count}个变体案例。

每个变体案例必须：
1. 保持相同的 case_type（案由）
2. 改变 fact_summary（事实摘要）中的具体事实细节（当事人名称、金额、时间、地点、情节变化等），使得每个案例反映该案由下的不同具体场景
3. 调整 keywords 以匹配新的事实
4. 保持 legal_basis 的法律准确性（可以引入该案由涉及的其他相关法条）
5. 根据事实调整 conclusion
6. difficulty 可以有所变化

种子案例：
- case_type: {case_type}
- keywords: {keywords}
- fact_summary: {fact_summary}
- legal_basis: {legal_basis}
- conclusion: {conclusion}
- difficulty: {difficulty}

请直接以JSON数组格式输出{variant_count}个变体（仅输出JSON，不要其他文字）：
[
  {{"case_type": "...", "keywords": "...", "fact_summary": "...", "legal_basis": "...", "conclusion": "...", "difficulty": "..."}},
  ...
]"""


def generate_variants(seed: dict, count: int = 8) -> list[dict]:
    """为一个种子案例生成变体"""
    prompt = VARIANT_PROMPT.format(
        variant_count=count,
        case_type=seed["case_type"],
        keywords=seed["keywords"],
        fact_summary=seed["fact_summary"],
        legal_basis=seed["legal_basis"],
        conclusion=seed["conclusion"],
        difficulty=seed["difficulty"],
    )
    try:
        resp = Generation.call(
            model=LLM_MODEL,
            api_key=DASHSCOPE_API_KEY,
            prompt=prompt,
            result_format="message",
            max_tokens=2048,
            temperature=0.7,
        )
        if resp.status_code == 200:
            content = resp.output.choices[0].message.content.strip()
            content = content.strip().lstrip("```json").rstrip("```").strip()
            import json
            variants = json.loads(content)
            return variants
        else:
            print(f"  API error: {resp.code} - {resp.message}")
            return []
    except Exception as e:
        print(f"  Error: {e}")
        return []


def main():
    force = len(sys.argv) > 1 and sys.argv[1] in ("--yes", "-y", "--force")

    print(f"初始化案例数据库...")
    init_db()
    initial_count = get_case_count()
    print(f"当前案例数: {initial_count}")

    if initial_count > 0:
        if force:
            print("--yes: 自动确认清空")
        else:
            resp = input("数据库已有数据，是否清空并重新生成？(y/N): ")
            if resp.lower() != 'y':
                print("已取消。")
                return
        import sqlite3
        from app.core.config import LEGAL_CASES_DB
        conn = sqlite3.connect(LEGAL_CASES_DB)
        conn.execute("DELETE FROM legal_cases")
        conn.commit()
        conn.close()
        print("已清空。")

    # 先插入所有种子案例
    print(f"\n插入 {len(SEED_SCENARIOS)} 个种子案例...")
    insert_cases(SEED_SCENARIOS)
    print(f"种子案例已入库。当前总数: {get_case_count()}")

    # 为每个种子生成变体
    variants_per_seed = 5  # 每个种子生成5个变体
    total_variants = 0
    print(f"\n为每个种子生成 {variants_per_seed} 个变体...")

    for i, seed in enumerate(SEED_SCENARIOS):
        print(f"[{i+1}/{len(SEED_SCENARIOS)}] {seed['case_type']}: {seed['keywords'][:40]}...")
        variants = generate_variants(seed, variants_per_seed)
        if variants:
            insert_cases(variants)
            total_variants += len(variants)
            print(f"  → 生成了 {len(variants)} 个变体")
        time.sleep(0.3)  # 避免 API 限流

    final_count = get_case_count()
    print(f"\n{'='*50}")
    print(f"生成完成！")
    print(f"种子案例: {len(SEED_SCENARIOS)}")
    print(f"生成变体: {total_variants}")
    print(f"案例总数: {final_count}")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()
