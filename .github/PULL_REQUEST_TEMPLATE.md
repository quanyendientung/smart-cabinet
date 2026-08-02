name: Pull Request
description: Submit changes for review
title: '[PR] '
labels: []
assignees: []

body:
  - type: markdown
    attributes:
      value: |
        ## Description
        Please describe your changes and the purpose of this PR.

  - type: textarea
    id: changes
    attributes:
      label: What Changed
      placeholder: |
        - Feature X now supports Y
        - Fixed bug where Z happened
        - Refactored component A for better performance

    validations:
      required: true

  - type: textarea
    id: testing
    attributes:
      label: Testing Done
      placeholder: |
        - [ ] Unit tests added/updated
        - [ ] Manual testing performed
        - [ ] Tested on iOS/Android
        - [ ] Edge cases handled

  - type: textarea
    id: screenshots
    attributes:
      label: Screenshots / Screen Recordings
      placeholder: Attach screenshots if UI was changed

  - type: textarea
    id: breaking
    attributes:
      label: Breaking Changes
      placeholder: List any breaking changes (or write "None")

  - type: textarea
    id: related
    attributes:
      label: Related Issues
      placeholder: |
        Fixes #123
        Related to #456

  - type: checkboxes
    id: checklist
    attributes:
      label: Checklist
      options:
        - label: Code follows project style guidelines
          required: true
        - label: Self-review completed
          required: true
        - label: Comments added for complex code
          required: true
        - label: Documentation updated (if applicable)
          required: true
        - label: No console.log or debug code
          required: true
        - label: All tests pass locally
          required: true

  - type: checkboxes
    id: security
    attributes:
      label: Security Checklist
      options:
        - label: No sensitive data exposed in code
          required: true
        - label: User input is properly sanitized
          required: true
        - label: SQL injection prevented
          required: true
        - label: XSS prevention in place
          required: true
