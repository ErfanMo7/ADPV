import type {
  KPICode,
  KpiSelection,
  ClauseSummary,
  StandardMapping,
  SmartContractModule,
} from "../types";

export async function fetchContracts(): Promise<string[]> {
  return new Promise((resolve) => {
    setTimeout(() => {
      resolve([
        "UF-642_GC_Executed",
        "UF-638_SHCC_CM",
        "UF-638_SHCC_AE",
        "UF-373_Collection_DB_Services",
      ]);
    }, 300);
  });
}

export async function analyzeContract(
  contractId: string,
  kpis: KpiSelection[]
): Promise<ClauseSummary[]> {
  return new Promise((resolve) => {
    setTimeout(() => {
      // Generate realistic ranked clauses based on selected KPIs
      const clauses: ClauseSummary[] = [
        {
          id: "UF-642_GC_Executed-1__333__42",
          contractId: contractId,
          sectionPath: "PART II > ARTICLE 14 > 14.7 Payment",
          primaryCategory: "Payment",
          frictions: ["Payment Friction", "Governance Rigidity", "Information Opacity"],
          kpisImpacted: ["COI", "CFA", "SDI", "DF"],
          scores: {
            COI: 1.16,
            SDI: 0.66,
            CFA: -1.28,
            DF: 1.75,
          },
          text: `333 South Garland Ave., Suite 1102
CITY - STATE - ZIP CODE Orlando, FL 32801
Bid tabulations with intended award(s) will be posted electronically for review by interested parties at https://procurement.ufl.edu/ and will remain posted for a period of 72 hours excluding Saturdays, Sundays, or state holidays. Failure to file a protest in accordance with Board of Governors (BOG) Regulation 18.002 or failure to post the bid tabulations may result in delays in payment processing. The Employer shall pay to the Contractor the amount certified in each Payment Certificate within 56 days after the Engineer receives the Statement and supporting documents, subject to Owner's review and approval.`,
        },
        {
          id: "UF-642_GC_Executed-1__10.2__22",
          contractId: contractId,
          sectionPath: "PART II > ARTICLE 10 > 10.2 Records",
          primaryCategory: "Information/Reporting",
          frictions: ["Governance Rigidity", "Information Opacity", "Payment Friction"],
          kpisImpacted: ["COI", "CFA", "DF"],
          scores: {
            COI: 1.01,
            SDI: 0.50,
            CFA: -1.23,
            DF: 0.76,
          },
          text: `10.2 For purposes hereof, Contractor's "records" means any and all information, materials and data of every kind and character, whether hard copy or in electronic form, which may, in Owner's judgment have any bearing on or pertain to the Contract for Construction, including, without limitation, books, subscriptions, recordings, agreements, purchase orders, leases, contracts, commitments, arrangements, notes, daily diaries, written policies and procedures, time sheets, payroll registers, payroll records, and all other documents and records of every kind and character.`,
        },
        {
          id: "UF-638_SHCC_AE_signed_contract-1__10.5__121",
          contractId: contractId,
          sectionPath: "ARTICLE 1 > ARTICLE 11 > 10.5 Accounting",
          primaryCategory: "Payment",
          frictions: ["Governance Rigidity", "Information Opacity", "Payment Friction"],
          kpisImpacted: ["COI", "CFA"],
          scores: {
            COI: 1.01,
            SDI: 0.45,
            CFA: -1.23,
            DF: 0.76,
          },
          text: `10.5 Accounting records of the Professional's and any consultants it may engage pursuant hereto pertaining to this Project shall be kept in accordance with a generally recognized accounting basis and shall be available to the Owner or the Owner's authorized representative at mutually convenient times for inspection, audit, and copying. The Owner reserves the right to audit all records related to payments and expenses.`,
        },
        {
          id: "UF-373_Collection_DB_Services-2__2.7__13",
          contractId: contractId,
          sectionPath: "PART I > SECTION 2 > 2.7 Review",
          primaryCategory: "Governance/Approvals",
          frictions: ["Governance Rigidity", "Information Opacity", "Payment Friction"],
          kpisImpacted: ["COI", "SDI", "DF"],
          scores: {
            COI: 1.01,
            SDI: 0.48,
            CFA: -1.23,
            DF: 0.82,
          },
          text: `2.7 Purpose of Owner's Review. Owner's review, inspection, or approval of any Work, Design Documents, Applications for Payment or other submittals shall be solely for the purpose of determining whether the same are generally consistent with Owner's Facilities Program, standards, policies and requirements. Such review, inspection or approval shall not relieve the Design/Builder of its responsibility for the accuracy, completeness, and coordination of the Work, Design Documents, Applications for Payment or other submittals.`,
        },
        {
          id: "UF-373_Collection_DB_Services-2__7.4.8.3__122",
          contractId: contractId,
          sectionPath: "PART II > ARTICLE 7 > 7.4.8.3 Disputes",
          primaryCategory: "Disputes/Claims",
          frictions: ["Governance Rigidity", "Information Opacity", "Dispute Latency"],
          kpisImpacted: ["SDI", "DF"],
          scores: {
            COI: 0.96,
            SDI: 0.51,
            CFA: -0.30,
            DF: 1.65,
          },
          text: `7.4.8.3 Change Order Disputed. If the Design/Builder disputes a change order decision pursuant to the procedures set forth herein, the Design/Builder shall provide written notice to the Owner within ten (10) days of receipt of the change order decision. The dispute shall be resolved through mediation, and if mediation fails, through binding arbitration in accordance with the rules of the American Arbitration Association.`,
        },
      ];

      // Filter and sort by selected KPIs
      const primaryKpi = kpis[0]?.kpi || "COI";
      const sorted = clauses
        .filter((c) => c.kpisImpacted.includes(primaryKpi))
        .sort((a, b) => b.scores[primaryKpi] - a.scores[primaryKpi]);

      resolve(sorted);
    }, 800);
  });
}

export async function fetchStandardMappings(
  clauseIds: string[]
): Promise<StandardMapping[]> {
  return new Promise((resolve) => {
    setTimeout(() => {
      const mappings: StandardMapping[] = clauseIds.map((clauseId) => {
        // Mock different mappings based on clause ID
        if (clauseId.includes("333__42") || clauseId.includes("10.5")) {
          return {
            clauseId,
            matchedStandardId: "FIDIC_Payment_1",
            confidence: 0.75,
            mappingRationale:
              "The extracted clause outlines payment terms contingent upon receipt and inspection of goods, which aligns with the standard clause's focus on the timing of payments after certification.",
            differences: [
              "The extracted clause specifies that payment is made after inspection and compliance, while the standard clause refers to payment after certification.",
              "The extracted clause mentions the requirement for an original invoice and purchase order number, which is not addressed in the standard clause.",
              "The standard clause specifies a 56-day period for payment, which is not explicitly mentioned in the extracted clause.",
            ],
            projectText: `The Employer shall pay to the Contractor the amount certified in each Payment Certificate within 56 days after the Engineer receives the Statement and supporting documents, subject to Owner's review and approval. Payment will be made by the University of Florida after the items awarded have been received, inspected, and found to comply with the specifications.`,
            standardText: `The Employer shall pay to the Contractor the amount certified in each Payment Certificate within 56 days after the Engineer receives the Statement and supporting documents.`,
          };
        } else if (clauseId.includes("7.4.8.3")) {
          return {
            clauseId,
            matchedStandardId: "FIDIC_Dispute_1",
            confidence: 0.85,
            mappingRationale:
              "Both clauses address dispute resolution procedures and notice requirements for claims, with similar structures for escalation.",
            differences: [
              "The extracted clause requires notice within 10 days, while the standard clause does not specify a timeframe.",
              "The extracted clause explicitly mentions mediation followed by arbitration, while the standard clause focuses on notice to the Engineer.",
              "The standard clause emphasizes describing the event or circumstance giving rise to the claim, which is less detailed in the extracted clause.",
            ],
            projectText: `If the Design/Builder disputes a change order decision pursuant to the procedures set forth herein, the Design/Builder shall provide written notice to the Owner within ten (10) days of receipt of the change order decision. The dispute shall be resolved through mediation, and if mediation fails, through binding arbitration.`,
            standardText: `If the Contractor considers itself to be entitled to any extension of the Time for Completion and/or any additional payment, the Contractor shall give notice to the Engineer, describing the event or circumstance giving rise to the claim.`,
          };
        } else {
          return {
            clauseId,
            matchedStandardId: "FIDIC_Payment_2",
            confidence: 0.65,
            mappingRationale:
              "The clause relates to payment processes and documentation requirements, though with different emphasis than the standard.",
            differences: [
              "The extracted clause focuses on record-keeping and audit rights, while the standard clause emphasizes monthly payment applications.",
              "The standard clause requires monthly Statements, which is not explicitly required in the extracted clause.",
            ],
            projectText: `Accounting records of the Professional's and any consultants it may engage pursuant hereto pertaining to this Project shall be kept in accordance with a generally recognized accounting basis and shall be available to the Owner or the Owner's authorized representative at mutually convenient times for inspection, audit, and copying.`,
            standardText: `The Contractor shall submit a Statement to the Engineer after the end of each month, showing in detail the amounts to which the Contractor considers itself to be entitled.`,
          };
        }
      });

      resolve(mappings);
    }, 600);
  });
}

export async function fetchSmartContractModules(
  clauseIds: string[],
  kpis: KPICode[]
): Promise<SmartContractModule[]> {
  return new Promise((resolve) => {
    setTimeout(() => {
      const modules: SmartContractModule[] = clauseIds.slice(0, 3).map((clauseId, idx) => {
        const primaryKpi = kpis[0] || "COI";
        const deltas: Record<KPICode, number> = {
          COI: -0.12,
          SDI: -0.08,
          CFA: 0.15,
          DF: -0.10,
        };

        return {
          clauseId,
          kpi: primaryKpi,
          moduleName: idx === 0 ? "PaymentEscrowModule_v1" : idx === 1 ? "LatePaymentPenaltyModule_v1" : "DisputeResolutionModule_v1",
          expectedDelta: deltas[primaryKpi],
          summary: idx === 0
            ? "Implements milestone-based escrow payments with automatic release upon certification, reducing payment friction and improving cash flow predictability."
            : idx === 1
            ? "Enforces late payment penalties with transparent interest calculation, incentivizing timely payments and reducing payment disputes."
            : "Automates dispute notice and escalation procedures with immutable timestamps, reducing dispute latency and governance rigidity.",
          contractCode: idx === 0
            ? `// Payment Escrow Module v1
pragma solidity ^0.8.20;

contract PaymentEscrowModule {
    address public employer;
    address public contractor;
    address public certifier; // Engineer or authorized certifier

    struct Milestone {
        uint256 amount;
        uint256 dueTimestamp;
        bool certified;
        bool released;
    }

    Milestone[] public milestones;

    event MilestoneCertified(uint256 indexed milestoneId, uint256 amount);
    event PaymentReleased(uint256 indexed milestoneId, uint256 amount);

    constructor(address _contractor, address _certifier) payable {
        employer = msg.sender;
        contractor = _contractor;
        certifier = _certifier;
    }

    function addMilestone(uint256 _amount, uint256 _dueTimestamp) external {
        require(msg.sender == employer, "Only employer");
        milestones.push(Milestone({
            amount: _amount,
            dueTimestamp: _dueTimestamp,
            certified: false,
            released: false
        }));
    }

    function certifyMilestone(uint256 index) external {
        require(msg.sender == certifier, "Only certifier");
        Milestone storage m = milestones[index];
        require(!m.certified, "Already certified");
        m.certified = true;
        emit MilestoneCertified(index, m.amount);
    }

    function releasePayment(uint256 index) external {
        require(msg.sender == employer, "Only employer");
        Milestone storage m = milestones[index];
        require(m.certified, "Not certified");
        require(!m.released, "Already released");
        require(block.timestamp >= m.dueTimestamp, "Too early");
        m.released = true;
        payable(contractor).transfer(m.amount);
        emit PaymentReleased(index, m.amount);
    }

    function getMilestoneStatus(uint256 index) external view returns (
        uint256 amount,
        bool certified,
        bool released
    ) {
        Milestone storage m = milestones[index];
        return (m.amount, m.certified, m.released);
    }
}`
            : idx === 1
            ? `// Late Payment Penalty Module v1
pragma solidity ^0.8.20;

contract LatePaymentPenaltyModule {
    address public employer;
    address public contractor;

    uint256 public invoiceAmount;
    uint256 public dueTimestamp;
    uint256 public annualInterestBps; // e.g., 500 = 5%

    event InvoiceIssued(uint256 amount, uint256 dueTimestamp);
    event PaymentReceived(uint256 amount, uint256 totalPaid);

    constructor(address _contractor, uint256 _annualInterestBps) payable {
        employer = msg.sender;
        contractor = _contractor;
        annualInterestBps = _annualInterestBps;
    }

    function issueInvoice(uint256 _amount, uint256 _dueTimestamp) external {
        require(msg.sender == employer, "Only employer");
        invoiceAmount = _amount;
        dueTimestamp = _dueTimestamp;
        emit InvoiceIssued(_amount, _dueTimestamp);
    }

    function pay() external payable {
        require(msg.sender == employer, "Only employer");
        require(invoiceAmount > 0, "No invoice");
        uint256 required = amountDue();
        require(msg.value >= required, "Insufficient payment");
        payable(contractor).transfer(msg.value);
        emit PaymentReceived(msg.value, required);
        invoiceAmount = 0;
    }

    function amountDue() public view returns (uint256) {
        if (block.timestamp <= dueTimestamp) {
            return invoiceAmount;
        }
        uint256 daysLate = (block.timestamp - dueTimestamp) / 1 days;
        uint256 interest = (invoiceAmount * annualInterestBps * daysLate) / 36500;
        return invoiceAmount + interest;
    }

    function getDaysLate() public view returns (uint256) {
        if (block.timestamp <= dueTimestamp) {
            return 0;
        }
        return (block.timestamp - dueTimestamp) / 1 days;
    }
}`
            : `// Dispute Resolution Module v1
pragma solidity ^0.8.20;

contract DisputeResolutionModule {
    address public owner;
    address public contractor;
    address public engineer;

    struct Dispute {
        uint256 id;
        string description;
        uint256 timestamp;
        bool resolved;
        address initiator;
    }

    Dispute[] public disputes;
    mapping(uint256 => bool) public disputeExists;

    event DisputeRaised(uint256 indexed disputeId, address indexed initiator, string description);
    event DisputeResolved(uint256 indexed disputeId);

    constructor(address _contractor, address _engineer) {
        owner = msg.sender;
        contractor = _contractor;
        engineer = _engineer;
    }

    function raiseDispute(string memory description) external returns (uint256) {
        require(
            msg.sender == contractor || msg.sender == owner,
            "Only contractor or owner"
        );
        uint256 disputeId = disputes.length;
        disputes.push(Dispute({
            id: disputeId,
            description: description,
            timestamp: block.timestamp,
            resolved: false,
            initiator: msg.sender
        }));
        disputeExists[disputeId] = true;
        emit DisputeRaised(disputeId, msg.sender, description);
        return disputeId;
    }

    function resolveDispute(uint256 disputeId) external {
        require(msg.sender == engineer || msg.sender == owner, "Not authorized");
        require(disputeExists[disputeId], "Dispute does not exist");
        Dispute storage d = disputes[disputeId];
        require(!d.resolved, "Already resolved");
        d.resolved = true;
        emit DisputeResolved(disputeId);
    }

    function getDispute(uint256 disputeId) external view returns (
        string memory description,
        uint256 timestamp,
        bool resolved
    ) {
        require(disputeExists[disputeId], "Dispute does not exist");
        Dispute storage d = disputes[disputeId];
        return (d.description, d.timestamp, d.resolved);
    }
}`,
          keyFunctions: idx === 0
            ? ["addMilestone", "certifyMilestone", "releasePayment", "getMilestoneStatus"]
            : idx === 1
            ? ["issueInvoice", "pay", "amountDue", "getDaysLate"]
            : ["raiseDispute", "resolveDispute", "getDispute"],
          assumptions: [
            "Contractor and employer addresses are known and verified",
            "Certifier/Engineer address is trusted and authorized",
            "Contract terms are encoded in milestone amounts and timestamps",
            "Sufficient funds are available in the contract for payments",
          ],
        };
      });

      resolve(modules);
    }, 700);
  });
}








