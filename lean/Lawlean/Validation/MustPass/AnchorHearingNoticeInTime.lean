-- SPDX-License-Identifier: Apache-2.0
import Lawlean.Foundation.Anchor

/-! 행정절차법 제38조 "공청회 개최 14일 전까지": for a hearing on day 100, a notice on day 85 is in time under both
readings of "전까지". -/

open Lawlean.Foundation

example (rd : BeforeReading) : InTimeBefore rd Statutes.AdminProcedure.A38.notice.mode.rule 100
    Statutes.AdminProcedure.A38.notice.length.toDays 85 := by
  cases rd <;> decide
