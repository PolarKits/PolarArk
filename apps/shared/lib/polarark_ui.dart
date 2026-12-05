import 'package:material_ui/material_ui.dart';

/// The shared desktop and mobile shell.
class PolarArkApp extends StatelessWidget {
  const PolarArkApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'PolarArk',
      theme: ThemeData(colorSchemeSeed: const Color(0xFF365E94)),
      darkTheme: ThemeData(
        colorSchemeSeed: const Color(0xFF9DC8FF),
        brightness: Brightness.dark,
      ),
      home: Scaffold(appBar: AppBar(title: const Text('PolarArk'))),
    );
  }
}
