import 'package:flutter_test/flutter_test.dart';
import 'package:polarark_ui/polarark_ui.dart';

void main() {
  testWidgets('the shared shell opens', (tester) async {
    await tester.pumpWidget(const PolarArkApp());

    expect(find.text('PolarArk'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
