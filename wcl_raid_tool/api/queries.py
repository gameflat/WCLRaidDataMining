REPORT_QUERY = """
query ReportQuery($code: String!) {
  reportData {
    report(code: $code) {
      code
      title
      startTime
      endTime
      zone {
        id
        name
      }
      fights {
        id
        name
        startTime
        endTime
        kill
        bossPercentage
        difficulty
        encounterID
      }
      masterData {
        actors {
          id
          name
          type
          server
          subType
        }
      }
    }
  }
}
"""

DAMAGE_EVENTS_QUERY = """
query DamageEvents($code: String!, $startTime: Float!, $endTime: Float!,
                   $sourceID: Int, $targetID: Int, $abilityID: Float, $limit: Int) {
  reportData {
    report(code: $code) {
      events(
        dataType: DamageDone
        startTime: $startTime
        endTime: $endTime
        sourceID: $sourceID
        targetID: $targetID
        abilityID: $abilityID
        limit: $limit
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""

HEALING_EVENTS_QUERY = """
query HealingEvents($code: String!, $startTime: Float!, $endTime: Float!,
                    $sourceID: Int, $targetID: Int, $abilityID: Float, $limit: Int) {
  reportData {
    report(code: $code) {
      events(
        dataType: Healing
        startTime: $startTime
        endTime: $endTime
        sourceID: $sourceID
        targetID: $targetID
        abilityID: $abilityID
        limit: $limit
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""

BUFF_EVENTS_QUERY = """
query BuffEvents($code: String!, $startTime: Float!, $endTime: Float!,
                 $sourceID: Int, $targetID: Int, $abilityID: Float, $limit: Int) {
  reportData {
    report(code: $code) {
      events(
        dataType: Buffs
        startTime: $startTime
        endTime: $endTime
        sourceID: $sourceID
        targetID: $targetID
        abilityID: $abilityID
        limit: $limit
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""

DEATH_EVENTS_QUERY = """
query DeathEvents($code: String!, $startTime: Float!, $endTime: Float!,
                  $sourceID: Int, $targetID: Int, $limit: Int) {
  reportData {
    report(code: $code) {
      events(
        dataType: Deaths
        startTime: $startTime
        endTime: $endTime
        sourceID: $sourceID
        targetID: $targetID
        limit: $limit
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""

INTERRUPT_EVENTS_QUERY = """
query InterruptEvents($code: String!, $startTime: Float!, $endTime: Float!,
                      $sourceID: Int, $targetID: Int, $abilityID: Float, $limit: Int) {
  reportData {
    report(code: $code) {
      events(
        dataType: Interrupts
        startTime: $startTime
        endTime: $endTime
        sourceID: $sourceID
        targetID: $targetID
        abilityID: $abilityID
        limit: $limit
      ) {
        data
        nextPageTimestamp
      }
    }
  }
}
"""
